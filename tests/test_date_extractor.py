"""
Unit-тесты для media_sorter/date_extractor.py:
- extract_date_from_filename (все шаблоны)
- _validate_date
- SUPPORTED_EXTENSIONS / IMAGE_EXTENSIONS / VIDEO_EXTENSIONS
- _extract_raw_scanner_info / is_scanned_negative (чтение EXIF сканера)
"""

from datetime import datetime, timedelta
from pathlib import Path

import pytest

from media_sorter.date_extractor import (
    FILENAME_DATE_PATTERNS,
    IMAGE_EXTENSIONS,
    SUPPORTED_EXTENSIONS,
    VIDEO_EXTENSIONS,
    extract_date_from_filename,
)


# ======================== SUPPORTED_EXTENSIONS ========================


class TestExtensions:
    def test_all_image_extensions_supported(self):
        for ext in [".jpg", ".jpeg", ".png", ".heic", ".heif", ".tiff", ".tif"]:
            assert ext in SUPPORTED_EXTENSIONS

    def test_all_raw_extensions_supported(self):
        for ext in [".raw", ".cr2", ".cr3", ".nef", ".arw", ".dng"]:
            assert ext in SUPPORTED_EXTENSIONS

    def test_all_video_extensions_supported(self):
        for ext in [".mp4", ".mov", ".avi", ".mkv", ".mts", ".3gp"]:
            assert ext in SUPPORTED_EXTENSIONS

    def test_image_extensions_subset(self):
        for ext in SUPPORTED_EXTENSIONS:
            if ext in VIDEO_EXTENSIONS:
                continue  # видео-расширения не входят в IMAGE_EXTENSIONS
            assert ext in IMAGE_EXTENSIONS or ext not in SUPPORTED_EXTENSIONS

    def test_no_overlap_image_video(self):
        assert IMAGE_EXTENSIONS.isdisjoint(VIDEO_EXTENSIONS)


# ======================== extract_date_from_filename ========================


class TestExtractDateFromFilename:
    """Тестирование 5 шаблонов из FILENAME_DATE_PATTERNS."""

    # --- Шаблон 1: IMG_20240513_142035 / VID_20240513_142035 ---

    def test_camera_img_full(self):
        dt = extract_date_from_filename(Path("IMG_20240513_142035.jpg"))
        assert dt == datetime(2024, 5, 13, 14, 20, 35)

    def test_camera_vid_full(self):
        dt = extract_date_from_filename(Path("VID_20240513_142035.mp4"))
        assert dt == datetime(2024, 5, 13, 14, 20, 35)

    def test_screenshot_full(self):
        dt = extract_date_from_filename(Path("Screenshot_20240513-142035.png"))
        assert dt == datetime(2024, 5, 13, 14, 20, 35)

    def test_numeric_full(self):
        dt = extract_date_from_filename(Path("20240513_142035.mp4"))
        assert dt == datetime(2024, 5, 13, 14, 20, 35)

    # --- Шаблон 2: 2024-05-13 14.20.35 / 2024-05-13_14-20-35 ---

    def test_dashed_with_space(self):
        dt = extract_date_from_filename(Path("2024-05-13 14.20.35.jpg"))
        assert dt == datetime(2024, 5, 13, 14, 20, 35)

    def test_dashed_with_underscore(self):
        dt = extract_date_from_filename(Path("2024-05-13_14-20-35.jpg"))
        assert dt == datetime(2024, 5, 13, 14, 20, 35)

    def test_screen_shot_with_at(self):
        dt = extract_date_from_filename(Path("Screen Shot 2024-05-13 at 14.20.35.png"))
        assert dt == datetime(2024, 5, 13, 14, 20, 35)

    def test_telegram_pattern(self):
        dt = extract_date_from_filename(Path("photo_2024-05-13_14-20-35.jpg"))
        assert dt == datetime(2024, 5, 13, 14, 20, 35)

    # --- Шаблон 3: IMG-20240513-WA / PXL_20240513 ---

    def test_whatsapp_img(self):
        dt = extract_date_from_filename(Path("IMG-20240513-WA0001.jpg"))
        assert dt == datetime(2024, 5, 13)

    def test_pxl(self):
        dt = extract_date_from_filename(Path("PXL_20240513_123456.jpg"))
        # PXL_20240513_123456 содержит и дату, и время
        assert dt == datetime(2024, 5, 13, 12, 34, 56)

    def test_vid_prefix(self):
        dt = extract_date_from_filename(Path("VID-20240513-WA0001.mp4"))
        assert dt == datetime(2024, 5, 13)

    # --- Шаблон 4: 2024-05-13 (только дата) ---

    def test_date_only_dashed(self):
        dt = extract_date_from_filename(Path("2024-05-13.jpg"))
        assert dt == datetime(2024, 5, 13)

    def test_date_only_underscore(self):
        dt = extract_date_from_filename(Path("2024_05_13.jpg"))
        assert dt == datetime(2024, 5, 13)

    # --- Шаблон 5: 20240513 (только дата, без разделителей) ---

    def test_date_only_numeric(self):
        dt = extract_date_from_filename(Path("20240513.jpg"))
        assert dt == datetime(2024, 5, 13)

    def test_date_only_numeric_with_underscore(self):
        dt = extract_date_from_filename(Path("2024_05_13.jpg"))
        assert dt == datetime(2024, 5, 13)

    # --- Крайние случаи ---

    def test_no_date_in_name(self):
        assert extract_date_from_filename(Path("random_file.jpg")) is None

    def test_empty_name(self):
        assert extract_date_from_filename(Path("")) is None

    def test_invalid_date(self):
        # 2024-13-45 — невалидная дата
        assert extract_date_from_filename(Path("2024-13-45.jpg")) is None

    def test_leap_year(self):
        dt = extract_date_from_filename(Path("2024-02-29.jpg"))
        assert dt == datetime(2024, 2, 29)

    def test_non_leap_year(self):
        # 2023-02-29 — невалидная дата
        assert extract_date_from_filename(Path("2023-02-29.jpg")) is None

    def test_path_with_directory(self):
        dt = extract_date_from_filename(Path("/some/path/IMG_20240513_142035.jpg"))
        assert dt == datetime(2024, 5, 13, 14, 20, 35)

    def test_uppercase_extension(self):
        dt = extract_date_from_filename(Path("IMG_20240513_142035.JPG"))
        assert dt == datetime(2024, 5, 13, 14, 20, 35)

    def test_heic_extension(self):
        dt = extract_date_from_filename(Path("IMG_20240513_142035.HEIC"))
        assert dt == datetime(2024, 5, 13, 14, 20, 35)

    def test_raw_extension(self):
        dt = extract_date_from_filename(Path("DSC_001.NEF"))
        assert dt is None  # NEF не содержит дату в имени

    def test_mp4_extension(self):
        dt = extract_date_from_filename(Path("VID_20240513_142035.mp4"))
        assert dt == datetime(2024, 5, 13, 14, 20, 35)


# ======================== _choose_video_date ========================
#
# Гибридное правило для видео: если метаданные и дата из имени расходятся
# в пределах суток, считаем это смещением часового пояса и берём метаданные;
# если сильнее — считаем creation_time мусорным и берём имя файла.


class TestChooseVideoDate:
    """Выбор даты видео между метаданными и именем файла."""

    NAME_DT = datetime(2024, 5, 13, 14, 20, 35)

    def test_only_filename(self):
        from media_sorter.date_extractor import _choose_video_date

        assert _choose_video_date(self.NAME_DT, None) == (self.NAME_DT, 'filename')

    def test_only_metadata(self):
        from media_sorter.date_extractor import _choose_video_date

        dt = datetime(2024, 5, 13, 14, 20, 35)
        assert _choose_video_date(None, dt) == (dt, 'video_metadata')

    def test_neither(self):
        from media_sorter.date_extractor import _choose_video_date

        assert _choose_video_date(None, None) == (None, None)

    def test_identical_prefers_metadata(self):
        from media_sorter.date_extractor import _choose_video_date

        assert _choose_video_date(self.NAME_DT, self.NAME_DT) == (
            self.NAME_DT, 'video_metadata'
        )

    @pytest.mark.parametrize(
        'hours',
        [1, 3, 6, 12, 14, 23, -1, -3, -6, -12, -14, -23],
    )
    def test_timezone_shift_trusts_metadata(self, hours):
        """Смещение в пределах суток — это часовой пояс, верим метаданным."""
        from media_sorter.date_extractor import _choose_video_date

        metadata = self.NAME_DT + timedelta(hours=hours)
        result, source = _choose_video_date(self.NAME_DT, metadata)

        assert source == 'video_metadata'
        assert result == metadata

    def test_exactly_24_hours_is_within_tolerance(self):
        """Граница включительная: ровно сутки ещё считаются поясом."""
        from media_sorter.date_extractor import (
            VIDEO_DATE_TOLERANCE,
            _choose_video_date,
        )

        metadata = self.NAME_DT + VIDEO_DATE_TOLERANCE
        assert _choose_video_date(self.NAME_DT, metadata)[1] == 'video_metadata'

    def test_just_over_24_hours_trusts_filename(self):
        from media_sorter.date_extractor import (
            VIDEO_DATE_TOLERANCE,
            _choose_video_date,
        )

        metadata = self.NAME_DT + VIDEO_DATE_TOLERANCE + timedelta(minutes=1)
        assert _choose_video_date(self.NAME_DT, metadata) == (self.NAME_DT, 'filename')

    @pytest.mark.parametrize('days', [2, 30, 365, -2, -30, -365])
    def test_stale_metadata_trusts_filename(self, days):
        """Перекодировка/монтаж: дата в метаданных сильно отличается — верим имени."""
        from media_sorter.date_extractor import _choose_video_date

        metadata = self.NAME_DT + timedelta(days=days)
        assert _choose_video_date(self.NAME_DT, metadata) == (self.NAME_DT, 'filename')

    def test_whole_year_shift_uses_filename(self):
        """Частый случай: creation_time = дата конвертации в следующем году."""
        from media_sorter.date_extractor import _choose_video_date

        filename_date = datetime(2023, 12, 31, 23, 0, 0)
        metadata = datetime(2024, 12, 31, 23, 0, 0)
        assert _choose_video_date(filename_date, metadata) == (filename_date, 'filename')


class TestGetCreationDateVideoHybrid:
    """Правило применяется в get_creation_date для видео (через подмену ffprobe)."""

    def test_metadata_near_filename_wins(self, tmp_path, monkeypatch):
        from media_sorter import date_extractor

        video = tmp_path / 'VID_20240513_142035.mp4'
        video.write_bytes(b'\x00\x00\x00\x1cftyp' + b'\x00' * 32)
        # Метаданные отличаются на 3 часа — часовой пояс
        monkeypatch.setattr(
            date_extractor,
            'extract_date_from_video',
            lambda p: datetime(2024, 5, 13, 11, 20, 35),
        )
        dt, source, approx = date_extractor.get_creation_date(video)

        assert (dt, source, approx) == (datetime(2024, 5, 13, 11, 20, 35), 'video_metadata', False)

    def test_metadata_far_from_filename_loses(self, tmp_path, monkeypatch):
        from media_sorter import date_extractor

        video = tmp_path / 'VID_20240513_142035.mp4'
        video.write_bytes(b'\x00\x00\x00\x1cftyp' + b'\x00' * 32)
        # Метаданные врут на год — берём имя файла
        monkeypatch.setattr(
            date_extractor,
            'extract_date_from_video',
            lambda p: datetime(2025, 8, 1, 10, 0, 0),
        )
        dt, source, approx = date_extractor.get_creation_date(video)

        assert (dt, source, approx) == (datetime(2024, 5, 13, 14, 20, 35), 'filename', False)

    def test_metadata_only_when_no_date_in_name(self, tmp_path, monkeypatch):
        from media_sorter import date_extractor

        video = tmp_path / 'clip.mp4'
        video.write_bytes(b'\x00\x00\x00\x1cftyp' + b'\x00' * 32)
        monkeypatch.setattr(
            date_extractor,
            'extract_date_from_video',
            lambda p: datetime(2021, 2, 3, 4, 5, 6),
        )
        dt, source, approx = date_extractor.get_creation_date(video)

        assert (dt, source) == (datetime(2021, 2, 3, 4, 5, 6), 'video_metadata')

    def test_no_date_anywhere_leaves_file_undated(self, tmp_path, monkeypatch):
        """Без имени и метаданных даты нет — файл уйдёт в «Дата_не_определена»."""
        from media_sorter import date_extractor

        video = tmp_path / 'clip.mp4'
        video.write_bytes(b'\x00' * 32)
        monkeypatch.setattr(date_extractor, 'extract_date_from_video', lambda p: None)

        assert date_extractor.get_creation_date(video) == (None, None, False)


# ======================== is_scanned_negative ========================
#
# Регрессия: в _extract_raw_scanner_info использовался ExifTags, который
# импортировался только локально внутри другой функции. Итого любое
# обращение падало с NameError, исключение глушилось в except Exception,
# и функция всегда возвращала False — папка «Негативы» никогда не
# заполнялась. Тесты фиксируют, что чтение EXIF реально работает.

pytest.importorskip("PIL", reason="Pillow нужен для записи тестовых EXIF")


def _write_raw_like(path: Path, **tags: str) -> Path:
    """
    Создаёт файл с RAW-расширением, несущий заданные EXIF-теги.

    Pillow не умеет писать RAW напрямую, поэтому пишем PNG с EXIF
    (теги сохраняются) и переименовываем в нужное расширение.
    """
    from PIL import Image, ExifTags

    if not tags:
        path.write_bytes(b"\x00" * 64)
        return path

    tag_ids = {name: tid for tid, name in ExifTags.TAGS.items()}
    img = Image.new("RGB", (8, 8))
    exif = img.getexif()
    for name, value in tags.items():
        exif[tag_ids[name]] = value
    tmp = path.with_name(path.stem + "_tmp.png")
    img.save(tmp, exif=exif)
    tmp.replace(path)
    return path


class TestExtractRawScannerInfo:
    """Чтение тегов камеры/сканера из EXIF (регрессия на NameError)."""

    def test_returns_model_tag(self, tmp_path):
        from media_sorter.date_extractor import _extract_raw_scanner_info

        path = _write_raw_like(tmp_path / "scan.nef", Model="Nikon COOLSCAN 5000")
        info = _extract_raw_scanner_info(path)
        assert info is not None, "EXIF прочитан не был (NameError проглочен?)"
        model, _maker = info
        assert "COOLSCAN" in model

    def test_returns_make_and_software_as_notes(self, tmp_path):
        from media_sorter.date_extractor import _extract_raw_scanner_info

        path = _write_raw_like(
            tmp_path / "scan.cr2",
            Model="NIKON D850",
            Make="NIKON CORPORATION",
            Software="Nikon Scan 4.0.3",
        )
        model, maker = _extract_raw_scanner_info(path)
        assert model == "NIKON D850"
        # Модель камеры не должна попасть в "notes", а Make и Software — должны.
        assert "NIKON CORPORATION" in maker
        assert "Nikon Scan" in maker

    def test_missing_tags_give_empty_strings(self, tmp_path):
        from media_sorter.date_extractor import _extract_raw_scanner_info

        path = _write_raw_like(tmp_path / "x.arw", Model="PENTAX K-1")
        model, maker = _extract_raw_scanner_info(path)
        assert model == "PENTAX K-1"
        assert maker == ""

    def test_file_without_exif(self, tmp_path):
        from media_sorter.date_extractor import _extract_raw_scanner_info

        path = _write_raw_like(tmp_path / "empty.dng")
        assert _extract_raw_scanner_info(path) is None

    def test_broken_file_does_not_raise(self, tmp_path):
        from media_sorter.date_extractor import _extract_raw_scanner_info

        path = tmp_path / "broken.nef"
        path.write_bytes(b"not an image at all")
        assert _extract_raw_scanner_info(path) is None


class TestIsScannedNegative:
    """Классификация RAW как сканированного негатива."""

    @pytest.mark.parametrize(
        "filename, tags",
        [
            ("coolscan.nef", {"Model": "Nikon SUPER COOLSCAN 5000 ED"}),
            ("nikonscan.cr2", {"Model": "NIKON D850", "Software": "Nikon Scan 4.0.3"}),
            ("v600.dng", {"Make": "Epson Perfection V600"}),
            ("plustek.cr2", {"Make": "Plustek OpticFilm 8200i"}),
            ("flatbed.nef", {"Model": "Flatbed Scan Film"}),
        ],
    )
    def test_scanner_files_detected(self, tmp_path, filename, tags):
        from media_sorter.date_extractor import is_scanned_negative

        path = _write_raw_like(tmp_path / filename, **tags)
        assert is_scanned_negative(path) is True

    @pytest.mark.parametrize(
        "filename, tags",
        [
            # Производители камер выпускают и другую технику — одного
            # названия бренда недостаточно для вердикта «негатив».
            ("canon.nef", {"Model": "Canon EOS 5D Mark IV", "Make": "Canon"}),
            ("nikon.arw", {"Model": "NIKON Z6", "Make": "NIKON CORPORATION"}),
            ("pentax.dng", {"Model": "PENTAX K-1", "Make": "RICOH IMAGING"}),
            ("hasselblad.nef", {"Model": "Hasselblad X2D", "Make": "Hasselblad"}),
            ("fuji.cr3", {"Model": "X-T5", "Make": "FUJIFILM"}),
            ("sony.arw", {"Model": "ILCE-7M3", "Make": "SONY"}),
        ],
    )
    def test_regular_camera_not_negative(self, tmp_path, filename, tags):
        from media_sorter.date_extractor import is_scanned_negative

        path = _write_raw_like(tmp_path / filename, **tags)
        assert is_scanned_negative(path) is False

    def test_no_exif_is_not_negative(self, tmp_path):
        from media_sorter.date_extractor import is_scanned_negative

        assert is_scanned_negative(_write_raw_like(tmp_path / "plain.arw")) is False

    def test_non_raw_extension_short_circuits(self, tmp_path):
        from media_sorter.date_extractor import is_scanned_negative

        path = tmp_path / "photo.jpg"
        path.write_bytes(b"\xff\xd8\xff\xe0" + b"\x00" * 64)
        assert is_scanned_negative(path) is False

    def test_scanner_brands_exclude_camera_makers(self):
        """
        Защита от повторения бага: производители камер не должны
        попадать в список «сканерных» брендов.
        """
        from media_sorter.date_extractor import SCANNER_BRANDS

        for camera_maker in ("canon", "nikon", "pentax", "fujifilm", "hasselblad", "sony"):
            assert camera_maker not in SCANNER_BRANDS
