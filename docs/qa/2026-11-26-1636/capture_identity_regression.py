"""Bounded real-demo follow-up of measured typo specificity regression."""
import capture_version_refresh as capture

if __name__ == "__main__":
    capture.HERE = capture.HERE / "identity-regression"
    capture.HERE.mkdir(exist_ok=True)
    capture.QUERIES = [
        "satra linux special edition",
        "atsra linux special edition",
        "satra linux",
        "astra linux special edition",
        "astra linux common edtion",
    ]
    capture.main()
