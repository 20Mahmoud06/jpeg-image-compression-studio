"""Compression Home Page with full backend integration."""

from __future__ import annotations

import logging
import math
from pathlib import Path
from typing import Any

import numpy as np
from PyQt6.QtCore import QSize, Qt, pyqtSignal
from PyQt6.QtGui import QImageReader, QPixmap
from PyQt6.QtWidgets import (
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from gui.app.application_state import ApplicationState, CompressionResultState
from gui.components import (
    ImagePreviewCard,
    MetricCard,
    QualitySliderWidget,
    SizeComparisonWidget,
)
from gui.components.icons import make_folder_icon, make_reset_icon
from gui.services.backend_service import BackendService, numpy_rgb_to_qimage
from gui.styles.theme import DIVIDER_COLOR, PRIMARY_BLUE, SECONDARY_TEAL
from gui.workers import CompressionWorker, DecompressionWorker

logger = logging.getLogger(__name__)

SUPPORTED_EXTENSIONS = {".png", ".jpg", ".jpeg"}


def format_file_size(num_bytes: int) -> str:
    """Format byte count into a human-readable string."""
    if num_bytes < 1024:
        return f"{num_bytes} B"
    if num_bytes < 1024 * 1024:
        return f"{num_bytes / 1024:.1f} KB"
    return f"{num_bytes / (1024 * 1024):.2f} MB"


class CompressionPage(QWidget):
    """Primary Image Compression page connected to the jpeg_studio backend."""

    status_changed = pyqtSignal(str, str)  # (state: 'ready'|'success'|'error', message)

    def __init__(
        self,
        app_state: ApplicationState | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._app_state = app_state or ApplicationState(self)
        self._current_image_path: Path | None = None
        self._original_array: np.ndarray | None = None
        self._worker: CompressionWorker | DecompressionWorker | None = None

        root = QVBoxLayout(self)
        root.setContentsMargins(28, 22, 28, 18)
        root.setSpacing(14)

        # 1. Page header
        header_col = QVBoxLayout()
        header_col.setSpacing(4)
        title = QLabel("Image Compression", self)
        title.setObjectName("PageTitle")
        subtitle = QLabel(
            "Compress images using our JPEG pipeline and compare quality", self
        )
        subtitle.setObjectName("PageSubtitle")
        header_col.addWidget(title)
        header_col.addWidget(subtitle)
        root.addLayout(header_col)

        # 2. Top action buttons
        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)

        self._open_btn = QPushButton(" Open Image", self)
        self._open_btn.setObjectName("PrimaryButton")
        self._open_btn.setIcon(make_folder_icon("#FFFFFF", 18))
        self._open_btn.setIconSize(QSize(18, 18))
        self._open_btn.setFixedHeight(38)
        self._open_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._open_btn.clicked.connect(self._on_open_clicked)

        self._compress_btn = QPushButton("Compress Image", self)
        self._compress_btn.setFixedHeight(38)
        self._compress_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._compress_btn.setStyleSheet(
            f"""
            QPushButton {{
                background-color: {SECONDARY_TEAL};
                color: #FFFFFF;
                border: none;
                border-radius: 8px;
                padding: 8px 18px;
                font-size: 13.5px;
                font-weight: 600;
            }}
            QPushButton:hover {{ background-color: #0D9488; }}
            QPushButton:disabled {{ background-color: #CBD5E1; color: #F8FAFC; }}
            """
        )
        self._compress_btn.clicked.connect(self.start_compression)

        self._save_jics_btn = QPushButton("Save Compressed File", self)
        self._save_jics_btn.setObjectName("SecondaryButton")
        self._save_jics_btn.setFixedHeight(38)
        self._save_jics_btn.setToolTip("Save custom .jics container file")
        self._save_jics_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._save_jics_btn.clicked.connect(self._on_save_jics_clicked)

        self._open_jics_btn = QPushButton("Open JICS", self)
        self._open_jics_btn.setObjectName("SecondaryButton")
        self._open_jics_btn.setFixedHeight(38)
        self._open_jics_btn.setToolTip("Open and decompress an existing .jics container")
        self._open_jics_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._open_jics_btn.clicked.connect(self._on_open_jics_clicked)

        self._save_image_btn = QPushButton("Save Reconstructed Image", self)
        self._save_image_btn.setObjectName("SecondaryButton")
        self._save_image_btn.setFixedHeight(38)
        self._save_image_btn.setToolTip("Save reconstructed image as PNG or JPEG")
        self._save_image_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._save_image_btn.clicked.connect(self._on_save_image_clicked)

        self._reset_btn = QPushButton(" Reset", self)
        self._reset_btn.setObjectName("SecondaryButton")
        self._reset_btn.setIcon(make_reset_icon("#0F172A", 18))
        self._reset_btn.setIconSize(QSize(18, 18))
        self._reset_btn.setFixedHeight(38)
        self._reset_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._reset_btn.clicked.connect(self.reset_all)

        btn_row.addWidget(self._open_btn)
        btn_row.addWidget(self._compress_btn)
        btn_row.addWidget(self._save_jics_btn)
        btn_row.addWidget(self._open_jics_btn)
        btn_row.addWidget(self._save_image_btn)
        btn_row.addStretch(1)
        btn_row.addWidget(self._reset_btn)
        root.addLayout(btn_row)

        # Indeterminate progress bar (visible only while worker runs)
        self._loading_bar = QProgressBar(self)
        self._loading_bar.setRange(0, 0)
        self._loading_bar.setFixedHeight(4)
        self._loading_bar.setTextVisible(False)
        self._loading_bar.setStyleSheet(
            f"""
            QProgressBar {{ background-color: #E2E8F0; border: none; border-radius: 2px; }}
            QProgressBar::chunk {{ background-color: {PRIMARY_BLUE}; border-radius: 2px; }}
            """
        )
        self._loading_bar.setVisible(False)
        root.addWidget(self._loading_bar)

        # 3. Two Image Preview Cards (side by side)
        previews_row = QHBoxLayout()
        previews_row.setSpacing(16)

        self.original_card = ImagePreviewCard(
            title="Original Image",
            empty_message="Drag & drop a PNG or JPEG image here,\nor click Open Image to browse",
            placeholder_kind="upload",
            allow_drop=True,
            default_footer="No image selected",
            parent=self,
        )
        self.original_card.file_dropped.connect(self.load_image_file)

        self.reconstructed_card = ImagePreviewCard(
            title="Reconstructed Image",
            empty_message="Your reconstructed image will appear here after compression.",
            placeholder_kind="reconstructed",
            allow_drop=False,
            default_footer="--",
            parent=self,
        )

        previews_row.addWidget(self.original_card, 1)
        previews_row.addWidget(self.reconstructed_card, 1)
        root.addLayout(previews_row, 1)

        # 4. Four Metric Cards
        metrics_row = QHBoxLayout()
        metrics_row.setSpacing(14)

        self.ratio_card = MetricCard("Compression Ratio (vs. Raw RGB)", "ratio", "--", self)
        self.ratio_card.setToolTip(
            "Ratio of uncompressed Raw RGB buffer size (W × H × 3) to JICS container size."
        )
        self.reduction_card = MetricCard("Size Reduction (vs. Raw RGB)", "reduction", "--", self)
        self.reduction_card.setToolTip(
            "Percentage size reduction from Raw RGB buffer size (W × H × 3) to JICS container size."
        )
        self.psnr_card = MetricCard("PSNR", "psnr", "--", self)
        self.ssim_card = MetricCard("SSIM", "ssim", "--", self)

        metrics_row.addWidget(self.ratio_card, 1)
        metrics_row.addWidget(self.reduction_card, 1)
        metrics_row.addWidget(self.psnr_card, 1)
        metrics_row.addWidget(self.ssim_card, 1)
        root.addLayout(metrics_row)

        # 5. Bottom Card: Size Comparison (left) + Quality Slider (right)
        bottom_card = QFrame(self)
        bottom_card.setObjectName("Card")
        bottom_layout = QHBoxLayout(bottom_card)
        bottom_layout.setContentsMargins(20, 16, 20, 16)
        bottom_layout.setSpacing(24)

        self.size_comparison = SizeComparisonWidget(bottom_card)
        divider = QFrame(bottom_card)
        divider.setFixedWidth(1)
        divider.setStyleSheet(f"background-color: {DIVIDER_COLOR};")
        self.quality_slider = QualitySliderWidget(bottom_card)

        bottom_layout.addWidget(self.size_comparison, 1)
        bottom_layout.addWidget(divider)
        bottom_layout.addWidget(self.quality_slider, 1)

        root.addWidget(bottom_card)
        self._sync_button_states()

    def is_busy(self) -> bool:
        return self._worker is not None

    def wait_for_worker(self, timeout_ms: int = 3000) -> None:
        if self._worker is not None and self._worker.isRunning():
            self._worker.wait(timeout_ms)

    def _sync_button_states(self) -> None:
        busy = self.is_busy()
        has_original = self._current_image_path is not None
        state = self._app_state.current
        has_container = state.container is not None
        has_reconstructed = state.reconstructed_array is not None

        self._open_btn.setEnabled(not busy)
        self._compress_btn.setEnabled(not busy and has_original)
        self._save_jics_btn.setVisible(has_container)
        self._save_jics_btn.setEnabled(not busy and has_container)
        self._open_jics_btn.setEnabled(not busy)
        self._save_image_btn.setVisible(has_reconstructed)
        self._save_image_btn.setEnabled(not busy and has_reconstructed)
        self._reset_btn.setEnabled(not busy)
        self.quality_slider.set_controls_enabled(not busy)
        self._loading_bar.setVisible(busy)

    def _on_open_clicked(self) -> None:
        if self.is_busy():
            return
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Select an Image",
            "",
            "Images (*.png *.jpg *.jpeg);;PNG Images (*.png);;JPEG Images (*.jpg *.jpeg)",
        )
        if file_path:
            self.load_image_file(file_path)

    def load_image_file(self, file_path: str) -> bool:
        """Validate and load an image file into the Original Image card."""
        if self.is_busy():
            return False

        path = Path(file_path)
        if not path.exists() or not path.is_file():
            self.status_changed.emit(
                "error", "Invalid selection • Please drop or select a valid image file"
            )
            return False

        if path.suffix.lower() not in SUPPORTED_EXTENSIONS:
            self.status_changed.emit(
                "error",
                f"Unsupported format ({path.suffix or 'unknown'}) • Only PNG and JPEG images are supported",
            )
            return False

        reader = QImageReader(str(path))
        reader.setAutoTransform(True)
        image = reader.read()
        if image.isNull() or image.width() <= 0 or image.height() <= 0:
            self.status_changed.emit(
                "error",
                f"Could not load '{path.name}' • The file may be corrupted or unreadable",
            )
            return False

        pixmap = QPixmap.fromImage(image)
        if pixmap.isNull():
            self.status_changed.emit(
                "error",
                f"Could not display '{path.name}' • Image conversion failed",
            )
            return False

        file_size = format_file_size(path.stat().st_size)
        metadata = f"{path.name} • File: {file_size} • {image.width()} × {image.height()}"

        self._current_image_path = path
        self._original_array = None
        self.original_card.set_image(pixmap, metadata)
        self.reconstructed_card.clear()
        self._reset_placeholders_only()
        self._app_state.clear()
        self._sync_button_states()
        self.status_changed.emit("success", f"Image loaded successfully • {path.name}")
        return True

    def start_compression(self) -> None:
        """Start background compression, reconstruction, and metric computation."""
        if self.is_busy():
            return
        if self._current_image_path is None:
            self.status_changed.emit(
                "error", "No image selected • Please open a PNG or JPEG image first"
            )
            return

        quality = self.quality_slider.value()
        mode = self.quality_slider.subsampling_mode()
        method = self.quality_slider.subsampling_method()

        # Release previous trace/container before starting a new compression run.
        self._app_state.clear()

        worker = CompressionWorker(
            image_path=self._current_image_path,
            quality=quality,
            subsampling_mode=mode,
            subsampling_method=method,
            cached_image=self._original_array,
            parent=self,
        )
        self._worker = worker
        worker.progress_message.connect(
            lambda msg: self.status_changed.emit("ready", msg)
        )
        worker.succeeded.connect(self._on_compression_succeeded)
        worker.failed.connect(self._on_worker_failed)
        worker.finished.connect(self._on_worker_finished)

        self.status_changed.emit(
            "ready",
            "Loading image..." if self._original_array is None else "Compressing image...",
        )
        self._sync_button_states()
        worker.start()

    def _on_compression_succeeded(self, payload: dict[str, Any]) -> None:
        reconstructed_array: np.ndarray = payload["reconstructed_array"]
        self._original_array = payload["original_array"]
        container_size: int = payload["container_size"]
        original_size: int = payload["original_size"]
        metrics: dict[str, float] = payload["metrics"]

        qimg = numpy_rgb_to_qimage(reconstructed_array)
        pixmap = QPixmap.fromImage(qimg)
        h, w = reconstructed_array.shape[:2]
        self.reconstructed_card.set_image(
            pixmap,
            f"Custom JICS Container • {format_file_size(container_size)} • {w} × {h}",
        )

        self._apply_metrics(metrics)
        orig_path: Path | None = payload.get("original_path")
        disk_text = (
            format_file_size(orig_path.stat().st_size)
            if orig_path is not None and orig_path.is_file()
            else "--"
        )
        self.size_comparison.set_sizes(
            original_size,
            container_size,
            format_file_size(original_size),
            format_file_size(container_size),
            disk_text,
        )

        new_state = CompressionResultState(
            original_path=payload["original_path"],
            original_array=payload["original_array"],
            quality=payload["quality"],
            subsampling_mode=payload["subsampling_mode"],
            subsampling_method=payload["subsampling_method"],
            container=payload["container"],
            container_size=container_size,
            original_size=original_size,
            reconstructed_array=reconstructed_array,
            metrics=metrics,
            metadata=payload["metadata"],
            trace=payload.get("trace"),
            is_jics_only=False,
        )
        self._app_state.set_result(new_state)
        self.status_changed.emit(
            "success",
            f"Compression complete • Q{payload['quality']} • {payload['subsampling_mode']} ({payload['subsampling_method']})",
        )

    def _on_open_jics_clicked(self) -> None:
        if self.is_busy():
            return
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Open JICS Container",
            "",
            "JPEG Image Compression Studio (*.jics)",
        )
        if not file_path:
            return
        self.open_jics_file(file_path)

    def open_jics_file(self, file_path: str | Path) -> None:
        """Load and decompress a .jics container file in the background."""
        if self.is_busy():
            return
        worker = DecompressionWorker(Path(file_path), parent=self)
        self._worker = worker
        worker.progress_message.connect(
            lambda msg: self.status_changed.emit("ready", msg)
        )
        worker.succeeded.connect(self._on_jics_loaded)
        worker.failed.connect(self._on_worker_failed)
        worker.finished.connect(self._on_worker_finished)

        self.status_changed.emit("ready", "Decompressing image...")
        self._sync_button_states()
        worker.start()

    def _on_jics_loaded(self, payload: dict[str, Any]) -> None:
        reconstructed_array: np.ndarray = payload["reconstructed_array"]
        container_size: int = payload["container_size"]
        jics_path: Path = payload["jics_path"]
        metadata: dict[str, Any] = payload["metadata"]

        self._current_image_path = None
        self._original_array = None
        self.original_card.clear()
        self._reset_placeholders_only()

        qimg = numpy_rgb_to_qimage(reconstructed_array)
        pixmap = QPixmap.fromImage(qimg)
        h, w = reconstructed_array.shape[:2]
        self.reconstructed_card.set_image(
            pixmap,
            f"{jics_path.name} (Custom JICS) • {format_file_size(container_size)} • {w} × {h}",
        )

        new_state = CompressionResultState(
            quality=int(metadata.get("quality", 70)),
            subsampling_mode=str(metadata.get("subsampling_mode", "4:2:2")),
            subsampling_method=str(metadata.get("subsampling_method", "average")),
            container=payload["container"],
            container_size=container_size,
            reconstructed_array=reconstructed_array,
            metadata=metadata,
            is_jics_only=True,
            saved_jics_path=jics_path,
        )
        self._app_state.set_result(new_state)
        self.status_changed.emit(
            "success", f"JICS container decompressed • {jics_path.name}"
        )

    def _on_save_jics_clicked(self) -> None:
        state = self._app_state.current
        if state.container is None:
            return
        default_name = (
            f"{state.original_path.stem}.jics" if state.original_path else "output.jics"
        )
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Save Compressed JICS File",
            default_name,
            "JPEG Image Compression Studio (*.jics)",
        )
        if not file_path:
            return
        out_path = Path(file_path)
        if out_path.suffix.lower() != ".jics":
            out_path = out_path.with_suffix(".jics")
        try:
            BackendService.save_jics(state.container, out_path)
            state.saved_jics_path = out_path
            self.status_changed.emit("success", f"Saved JICS container • {out_path.name}")
        except Exception as exc:  # noqa: BLE001
            logger.exception("Failed to save JICS container")
            self.status_changed.emit("error", f"Failed to save JICS file: {exc}")
            QMessageBox.warning(self, "Save Error", f"Could not save JICS file:\n{exc}")

    def _on_save_image_clicked(self) -> None:
        state = self._app_state.current
        if state.reconstructed_array is None:
            return
        default_name = (
            f"{state.original_path.stem}_reconstructed.png"
            if state.original_path
            else "reconstructed.png"
        )
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Save Reconstructed Image",
            default_name,
            "PNG Image (*.png);;JPEG Image (*.jpg *.jpeg)",
        )
        if not file_path:
            return
        try:
            BackendService.save_rgb_image(state.reconstructed_array, file_path)
            self.status_changed.emit(
                "success", f"Saved reconstructed image • {Path(file_path).name}"
            )
        except Exception as exc:  # noqa: BLE001
            logger.exception("Failed to save reconstructed image")
            self.status_changed.emit("error", f"Failed to save image: {exc}")
            QMessageBox.warning(self, "Save Error", f"Could not save image:\n{exc}")

    def _on_worker_failed(self, message: str) -> None:
        logger.error("Worker error: %s", message)
        self.status_changed.emit("error", message)

    def _on_worker_finished(self) -> None:
        worker = self._worker
        self._worker = None
        if worker is not None:
            worker.deleteLater()
        self._sync_button_states()

    def _apply_metrics(self, metrics: dict[str, float]) -> None:
        ratio = metrics.get("compression_ratio", 0.0)
        reduction = metrics.get("size_reduction", 0.0)
        psnr = metrics.get("psnr", 0.0)
        ssim = metrics.get("ssim", 0.0)

        self.ratio_card.set_value(f"{ratio:.2f} : 1")
        self.reduction_card.set_value(f"{reduction:.1f}%")
        self.psnr_card.set_value("∞ dB" if math.isinf(psnr) else f"{psnr:.2f} dB")
        self.ssim_card.set_value(f"{ssim:.3f}")

    def _reset_placeholders_only(self) -> None:
        self.ratio_card.reset()
        self.reduction_card.reset()
        self.psnr_card.reset()
        self.ssim_card.reset()
        self.size_comparison.reset()

    def reset_all(self) -> None:
        """Restore the Compression page to its initial empty state."""
        if self.is_busy():
            return
        self._current_image_path = None
        self._original_array = None
        self.original_card.clear()
        self.reconstructed_card.clear()
        self._reset_placeholders_only()
        self.quality_slider.reset()
        self._app_state.clear()
        self._sync_button_states()
        self.status_changed.emit("ready", "Ready • Select an image to get started")
