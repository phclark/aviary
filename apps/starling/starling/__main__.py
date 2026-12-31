if __name__ == "__main__":
    from multiprocessing import freeze_support

    freeze_support()
    import sys

    if sys.argv[1:2] == ["--self-test"]:
        from pathlib import Path

        from starling.smoke import run

        run(Path(sys.argv[2]) if len(sys.argv) > 2 else None)
    else:
        from starling.app import main

        main()
