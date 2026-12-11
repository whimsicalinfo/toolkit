from toolkit.core.logger import get_logger

logger = get_logger(__name__)


def main() -> None:
    logger.info("coreロガーの呼び出しに成功しました")


if __name__ == "__main__":
    main()
