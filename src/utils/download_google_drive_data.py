from pathlib import Path
import gdown
import sys


# ============================================================
# CONFIGURATION
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

DRIVE_FOLDER_URL = (
    "https://drive.google.com/drive/folders/"
    "1T7BP3dhZtp1J3t-5Tu_2_IsrgDGMl_UL"
)

DOWNLOAD_DIR = PROJECT_ROOT / "data"


# ============================================================
# DOWNLOAD
# ============================================================

def DOWNLOAD_GOOGLE_DRIVE_FOLDER():

    DOWNLOAD_DIR.mkdir(parents=True, exist_ok=True)

    print("=" * 60)
    print("GOOGLE DRIVE DATA DOWNLOAD")
    print("=" * 60)

    print(f"Destination: {DOWNLOAD_DIR}")

    try:
        downloaded_files = gdown.download_folder(
            url=DRIVE_FOLDER_URL,
            output=str(DOWNLOAD_DIR),
            quiet=False,
            use_cookies=False,
            remaining_ok=True,
        )

        if not downloaded_files:
            print("\nWARNING: No files were downloaded.")
            return False

        print(f"\nDownloaded files: {len(downloaded_files)}")
        print("DOWNLOAD COMPLETED")

        return True

    except Exception as error:
        print(f"\nDOWNLOAD FAILED: {error}")
        return False


# ============================================================
# ENTRY POINT
# ============================================================

if __name__ == "__main__":
    SUCCESS = DOWNLOAD_GOOGLE_DRIVE_FOLDER()
    sys.exit(0 if SUCCESS else 1)