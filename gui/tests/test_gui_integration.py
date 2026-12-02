"""GUI integration tests for JPEG Image Compression Studio."""

from __future__ import annotations

import gc
import sys
import tempfile
import weakref
from pathlib import Path

import numpy as np
from PIL import Image
from PyQt6.QtCore import QEventLoop
from PyQt6.QtWidgets import QApplication

from gui.app import MainWindow
from gui.services.backend_service import BackendService, analyze_block_entropy
from gui.styles import APP_STYLESHEET
from jpeg_studio.core.entropy.entropy_coding import run_length_encode
from jpeg_studio.core.entropy.zigzag import zigzag_order
from jpeg_studio.core.quantization.quantization import get_quantization_matrix
from jpeg_studio.pipeline import compress_image


_APP: QApplication | None = None


def _get_app() -> QApplication:
    global _APP
    app = QApplication.instance()
    if app is None:
        app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setStyleSheet(APP_STYLESHEET)
    _APP = app
    return app


def _wait_worker(win: MainWindow) -> None:
    page = win.compression_page
    if page._worker is not None and page._worker.isRunning():
        loop = QEventLoop()
        page._worker.finished.connect(loop.quit)
        loop.exec()
    QApplication.processEvents()


def test_full_compression_and_jics_round_trip() -> None:
    _get_app()
    win = MainWindow()
    page = win.compression_page

    # About page must be completely removed
    assert "about" not in win.sidebar._items
    assert list(win.sidebar._items.keys()) == ["compression", "pipeline"]
    assert win.stack.count() == 2

    # Slider labels match 1% -> 100% direction
    slider_labels = [lbl.text() for lbl in page.quality_slider.findChildren(type(page.ratio_card._value_label))]
    assert "Lower Quality / Smaller File" in slider_labels
    assert "Higher Quality / Larger File" in slider_labels

    # Save actions hidden before data is available
    assert page._save_jics_btn.isHidden() is True
    assert page._save_image_btn.isHidden() is True

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        src_img = tmp / "sample.png"
        # Create a small 48x32 gradient image for fast, deterministic compression
        arr = np.zeros((32, 48, 3), dtype=np.uint8)
        arr[:, :, 0] = np.linspace(20, 230, 48, dtype=np.uint8)
        arr[:, :, 1] = np.linspace(40, 200, 32, dtype=np.uint8)[:, None]
        arr[:, :, 2] = 120
        Image.fromarray(arr, mode="RGB").save(src_img)

        # 1. Load PNG
        assert page.load_image_file(str(src_img)) is True
        assert page._compress_btn.isEnabled() is True

        # 2. Compress at Q=70, 4:2:2
        assert page.quality_slider.value() == 70
        assert page.quality_slider.subsampling_mode() == "4:2:2"
        page.start_compression()
        assert page.is_busy() is True or win.app_state.current.container is not None
        _wait_worker(win)

        state = win.app_state.current
        assert state.container is not None
        assert state.reconstructed_array is not None
        assert state.reconstructed_array.shape == (32, 48, 3)
        assert state.reconstructed_array.dtype == np.uint8
        assert state.metrics is not None
        assert page.ratio_card._value_label.text().endswith(": 1")
        assert page.reduction_card._value_label.text().endswith("%")
        assert "dB" in page.psnr_card._value_label.text()
        assert page.ssim_card._value_label.text() != "--"
        assert page._save_jics_btn.isHidden() is False
        assert page._save_image_btn.isHidden() is False
        assert "Disk File (PNG/JPG):" in page.size_comparison._disk_file_label.text()

        # 3. Changing quality does not alter existing result until re-compressed
        prev_container_size = state.container_size
        page.quality_slider._slider.setValue(40)
        QApplication.processEvents()
        assert win.app_state.current.container_size == prev_container_size

        # 4. Test 4:4:4 mode
        page.quality_slider._mode_combo.setCurrentText("4:4:4")
        page.start_compression()
        _wait_worker(win)
        assert win.app_state.current.subsampling_mode == "4:4:4"

        # 5. Save and reload .jics container
        jics_path = tmp / "out.jics"
        BackendService.save_jics(win.app_state.current.container, jics_path)
        loaded_container, _ = BackendService.load_jics(jics_path)
        reconstructed_from_disk = BackendService.decompress(loaded_container)
        assert np.array_equal(
            reconstructed_from_disk, win.app_state.current.reconstructed_array
        )

        # 6. Save reconstructed PNG and verify it opens
        recon_png = tmp / "reconstructed.png"
        BackendService.save_rgb_image(reconstructed_from_disk, recon_png)
        with Image.open(recon_png) as img:
            assert img.size == (48, 32)

        # 7. Pipeline page reflects active real trace & all 8 stages work
        win.sidebar._on_item_clicked("pipeline")
        QApplication.processEvents()
        pp = win.pipeline_page
        assert "Real Trace:" in pp._context_badge.text()
        assert win.app_state.current.trace is not None

        trace = win.app_state.current.trace
        y_comp = trace["components"]["Y"]
        # Verify block consistency across stages 3, 4, 5, 6, 7, 8
        assert zigzag_order(y_comp["quantized_blocks"][0]) == y_comp["zigzag_blocks"][0]
        assert y_comp["quantization_table"] == get_quantization_matrix("Y", 40)
        ent0 = analyze_block_entropy(
            y_comp["zigzag_blocks"], 0, y_comp["dc_codes"], y_comp["ac_codes"]
        )
        ent1 = analyze_block_entropy(
            y_comp["zigzag_blocks"], 1, y_comp["dc_codes"], y_comp["ac_codes"]
        )
        assert ent0["previous_dc"] == 0
        assert ent1["previous_dc"] == y_comp["zigzag_blocks"][0][0]
        assert ent1["dc_diff"] == y_comp["zigzag_blocks"][1][0] - y_comp["zigzag_blocks"][0][0]
        assert ent0["rle_pairs"] == run_length_encode(y_comp["zigzag_blocks"][0][1:])
        assert y_comp["bit_length"] == win.app_state.current.metadata["components"]["Y"]["bit_length"]
        assert len(y_comp["bitstream_preview"]) <= 512

        for stage_num in range(1, 9):
            pp.select_stage(stage_num)
            QApplication.processEvents()
            assert pp.current_stage == stage_num

        # 8. Reset clears stale trace and releases memory
        y_plane_ref = weakref.ref(trace["y"])
        del trace, y_comp
        win.sidebar._on_item_clicked("compression")
        QApplication.processEvents()
        page.reset_all()
        QApplication.processEvents()
        gc.collect()
        assert win.app_state.current.container is None
        assert win.app_state.current.trace is None
        assert y_plane_ref() is None
        assert page.ratio_card._value_label.text() == "--"
        assert page.reconstructed_card._source_pixmap is None
        assert pp._context_badge.text() == "Illustrative Visualization"

    win.close()


def test_collect_trace_preserves_exact_compression_output() -> None:
    arr = np.zeros((24, 32, 3), dtype=np.uint8)
    arr[:, :, 0] = 180
    arr[:, :, 1] = 110
    arr[:, :, 2] = 60

    plain = compress_image(arr, quality=65, subsampling_mode="4:2:2", subsampling_method="average")
    traced = compress_image(
        arr, quality=65, subsampling_mode="4:2:2", subsampling_method="average", collect_trace=True
    )

    assert "trace" not in plain
    assert "trace" in traced
    assert plain["compressed_data"] == traced["compressed_data"]
    assert plain["container_size"] == traced["container_size"]
    assert plain["metadata"] == traced["metadata"]


def test_open_jics_without_trace_shows_unavailable_message() -> None:
    _get_app()
    win = MainWindow()
    page = win.compression_page

    arr = np.full((16, 16, 3), 120, dtype=np.uint8)
    res = compress_image(arr, quality=70, subsampling_mode="4:4:4")

    with tempfile.TemporaryDirectory() as tmpdir:
        jics_path = Path(tmpdir) / "only.jics"
        BackendService.save_jics(res["container"], jics_path)
        container, size = BackendService.load_jics(jics_path)
        recon = BackendService.decompress(container)
        page._on_jics_loaded(
            {
                "jics_path": jics_path,
                "container": container,
                "metadata": container["metadata"],
                "container_size": size,
                "reconstructed_array": recon,
            }
        )
        QApplication.processEvents()

        assert win.app_state.current.is_jics_only is True
        assert win.app_state.current.trace is None
        assert page.ratio_card._value_label.text() == "--"
        assert "unavailable" in win.pipeline_page.about_panel._body.text().lower()
        # Pipeline panels must show unavailable text, not illustrative canvas
        win.pipeline_page.select_stage(4)
        QApplication.processEvents()
        assert win.pipeline_page.input_panel._stack.currentIndex() == 3
        assert "unavailable" in win.pipeline_page.input_panel._text_box.text().lower()
        assert win.pipeline_page.heatmap_panel._stack.currentIndex() == 4
        assert "unavailable" in win.pipeline_page.heatmap_panel._text_view.toPlainText().lower()

        # Verify all 8 stages avoid illustrative canvas in JICS-only mode
        for stage_num in range(1, 9):
            win.pipeline_page.select_stage(stage_num)
            QApplication.processEvents()
            assert win.pipeline_page.input_panel._stack.currentIndex() == 3
            assert win.pipeline_page.heatmap_panel._stack.currentIndex() == 4

    win.close()


def test_lazy_trace_views_match_exact_encoder_on_non_multiple_of_8() -> None:
    from jpeg_studio.core.color.conversion import rgb_to_ycbcr
    from jpeg_studio.core.quantization.quantization import quantize_block
    from jpeg_studio.core.transforms.blocking import process_image
    from jpeg_studio.core.transforms.dct import forward_dct
    from jpeg_studio.utils.subsampling_utils import downsample_chroma_safe

    rng = np.random.default_rng(42)
    arr = rng.integers(0, 256, size=(19, 27, 3), dtype=np.uint8)

    plain = compress_image(arr, quality=55, subsampling_mode="4:2:2", collect_trace=False)
    traced = compress_image(arr, quality=55, subsampling_mode="4:2:2", collect_trace=True)
    assert plain["compressed_data"] == traced["compressed_data"]

    y, cb, cr = rgb_to_ycbcr(arr)
    cb_sub, cr_sub, _ = downsample_chroma_safe(cb, cr, mode="4:2:2", method="average")
    proc = process_image(y, cb_sub, cr_sub)
    trace = traced["trace"]

    for ch in ("Y", "Cb", "Cr"):
        comp = trace["components"][ch]
        q_table = get_quantization_matrix(ch, 55)
        assert comp["quantization_table"] == q_table
        assert len(comp["shifted_blocks"]) == len(proc[ch]["blocks"])
        for idx, expected_shifted in enumerate(proc[ch]["blocks"]):
            assert np.allclose(comp["shifted_blocks"][idx], expected_shifted)
            expected_dct = forward_dct(expected_shifted)
            assert np.allclose(comp["dct_blocks"][idx], expected_dct)
            expected_q = quantize_block(expected_dct, q_table)
            assert comp["quantized_blocks"][idx] == expected_q
            assert comp["zigzag_blocks"][idx] == zigzag_order(expected_q)


def test_recompression_releases_old_trace_and_resets_navigation() -> None:
    _get_app()
    win = MainWindow()
    page = win.compression_page
    pp = win.pipeline_page

    with tempfile.TemporaryDirectory() as tmpdir:
        src_img = Path(tmpdir) / "recomp.png"
        arr = np.full((32, 48, 3), 140, dtype=np.uint8)
        Image.fromarray(arr, mode="RGB").save(src_img)

        assert page.load_image_file(str(src_img)) is True
        page.start_compression()
        _wait_worker(win)

        first_trace = win.app_state.current.trace
        assert first_trace is not None
        first_y_ref = weakref.ref(first_trace["y"])
        del first_trace

        # Navigate to Cb and block 1
        pp.select_stage(4)
        pp._channel_combo.setCurrentText("Cb")
        pp._block_spin.setValue(1)
        QApplication.processEvents()
        assert pp._selected_channel == "Cb"
        assert pp._selected_block_idx == 1

        # Start a new compression: old trace must be released
        page.quality_slider._slider.setValue(35)
        page.start_compression()
        gc.collect()
        assert first_y_ref() is None
        _wait_worker(win)

        assert win.app_state.current.trace is not None
        assert win.app_state.current.trace["quality"] == 35
        assert pp._selected_block_idx == 0

    win.close()


def test_loading_bar_button_locking_and_error_recovery() -> None:
    _get_app()
    win = MainWindow()
    page = win.compression_page
    statuses: list[tuple[str, str]] = []
    page.status_changed.connect(lambda st, msg: statuses.append((st, msg)))

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        src_img = tmp / "sample.png"
        arr = np.full((24, 32, 3), 128, dtype=np.uint8)
        Image.fromarray(arr, mode="RGB").save(src_img)

        assert page.load_image_file(str(src_img)) is True
        statuses.clear()

        # 1. Loading state during compression: progress bar visible, buttons disabled
        page.start_compression()
        assert page.is_busy() is True
        assert page._loading_bar.isHidden() is False
        assert page._loading_bar.minimum() == 0 and page._loading_bar.maximum() == 0
        assert page._open_btn.isEnabled() is False
        assert page._compress_btn.isEnabled() is False
        assert page._open_jics_btn.isEnabled() is False
        assert page._reset_btn.isEnabled() is False
        assert statuses[0] == ("ready", "Loading image...")

        _wait_worker(win)

        # Controls restored and progress bar hidden on completion
        assert page.is_busy() is False
        assert page._loading_bar.isHidden() is True
        assert page._open_btn.isEnabled() is True
        assert page._compress_btn.isEnabled() is True
        assert page._open_jics_btn.isEnabled() is True
        assert page._reset_btn.isEnabled() is True
        assert statuses[-1][0] == "success"

        # 2. Loading state & error handling on corrupt .jics file
        bad_jics = tmp / "corrupt.jics"
        bad_jics.write_bytes(b"NOT_A_VALID_JICS_FILE")
        statuses.clear()

        page.open_jics_file(bad_jics)
        assert page.is_busy() is True
        assert page._loading_bar.isHidden() is False
        assert page._open_jics_btn.isEnabled() is False
        assert statuses[0] == ("ready", "Decompressing image...")

        _wait_worker(win)

        assert page.is_busy() is False
        assert page._loading_bar.isHidden() is True
        assert page._open_btn.isEnabled() is True
        assert page._open_jics_btn.isEnabled() is True
        assert page._reset_btn.isEnabled() is True
        assert any(st == "error" for st, _ in statuses)

    win.close()


def test_open_jics_workflow_and_error_cases() -> None:
    from PyQt6.QtCore import QTimer

    _get_app()
    win = MainWindow()
    page = win.compression_page
    statuses: list[tuple[str, str]] = []
    page.status_changed.connect(lambda st, msg: statuses.append((st, msg)))

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)

        # 1. Unsupported and corrupted image files
        bad_ext = tmp / "notes.txt"
        bad_ext.write_text("not an image", encoding="utf-8")
        assert page.load_image_file(str(bad_ext)) is False
        assert statuses[-1][0] == "error"

        bad_png = tmp / "broken.png"
        bad_png.write_bytes(b"NOT_A_PNG")
        assert page.load_image_file(str(bad_png)) is False
        assert statuses[-1][0] == "error"

        # 2. Successful compression, verify GUI event loop ticks while worker runs
        src_img = tmp / "src.png"
        arr = np.full((64, 64, 3), 110, dtype=np.uint8)
        Image.fromarray(arr, mode="RGB").save(src_img)
        assert page.load_image_file(str(src_img)) is True

        timer_ticks = 0
        timer = QTimer()
        timer.setInterval(10)

        def _tick() -> None:
            nonlocal timer_ticks
            timer_ticks += 1

        timer.timeout.connect(_tick)
        timer.start()
        page.start_compression()
        _wait_worker(win)
        timer.stop()
        assert timer_ticks >= 1  # GUI thread remained responsive

        jics1 = tmp / "first.jics"
        BackendService.save_jics(win.app_state.current.container, jics1)

        # Create a second JICS file with different dimensions
        arr2 = np.full((32, 48, 3), 180, dtype=np.uint8)
        res2 = compress_image(arr2, quality=60, subsampling_mode="4:4:4")
        jics2 = tmp / "second.jics"
        BackendService.save_jics(res2["container"], jics2)

        # 3. Open JICS after a previous successful compression
        statuses.clear()
        page.open_jics_file(jics1)
        assert page.is_busy() is True
        _wait_worker(win)

        assert page.is_busy() is False
        assert page._loading_bar.isHidden() is True
        assert win.app_state.current.is_jics_only is True
        assert win.app_state.current.reconstructed_array is not None
        assert win.app_state.current.reconstructed_array.shape == (64, 64, 3)
        assert page.reconstructed_card._source_pixmap is not None
        assert page.original_card._source_pixmap is None
        assert page.ratio_card._value_label.text() == "--"
        assert page._save_image_btn.isHidden() is False
        assert page._save_image_btn.isEnabled() is True
        assert "unavailable" in win.pipeline_page.about_panel._body.text().lower()

        # Export reconstructed PNG from opened JICS
        exported_png = tmp / "exported_from_jics.png"
        BackendService.save_rgb_image(win.app_state.current.reconstructed_array, exported_png)
        with Image.open(exported_png) as img:
            assert img.size == (64, 64)

        # 4. Repeated Open JICS operation
        page.open_jics_file(jics2)
        _wait_worker(win)
        assert win.app_state.current.reconstructed_array.shape == (32, 48, 3)
        assert statuses[-1][0] == "success"

        # 5. Decompression failure on valid JICS container with corrupted Huffman bitstream
        from jpeg_studio.storage.compression_container import create_container

        bad_payload = bytes([b ^ 0xFF for b in res2["container"]["payload"]])
        corrupt_payload_container = create_container(
            dict(res2["container"]["metadata"]),
            bad_payload,
        )
        corrupt_payload_jics = tmp / "corrupt_stream.jics"
        BackendService.save_jics(corrupt_payload_container, corrupt_payload_jics)
        statuses.clear()
        page.open_jics_file(corrupt_payload_jics)
        _wait_worker(win)
        assert page.is_busy() is False
        assert page._loading_bar.isHidden() is True
        assert any(st == "error" for st, _ in statuses)

    win.close()
