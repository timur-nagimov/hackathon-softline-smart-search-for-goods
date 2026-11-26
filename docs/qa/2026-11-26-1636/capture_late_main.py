"""Focused real-demo update after the late frontend-only main merge."""
import capture_version_refresh as capture

if __name__ == "__main__":
    capture.HERE = capture.HERE / "late-main"
    capture.HERE.mkdir(exist_ok=True)
    capture.QUERIES = [
        "astra linux", "astra linux common edtion", "atsra linux special edition",
        "Microsoft Office 2021 для дома и бизнеса", "маршрутизатор",
    ]
    capture.main()
