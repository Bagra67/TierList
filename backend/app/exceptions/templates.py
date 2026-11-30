class TemplateNotFoundError(Exception):
    pass


class TemplateHasNoTilesError(Exception):
    pass


class TemplateHiddenError(Exception):
    pass


class TemplateModerationConflictError(Exception):
    pass


class TierNotFoundError(Exception):
    pass


class LastTierError(Exception):
    pass


class TileNotFoundError(Exception):
    pass


class TileEmptyError(Exception):
    pass


class InvalidTagError(Exception):
    pass


class TemplateCreationLimitReachedError(Exception):
    def __init__(self, max_templates: int) -> None:
        super().__init__(max_templates)
        self.max_templates = max_templates


class TileLimitReachedError(Exception):
    def __init__(self, max_tiles: int) -> None:
        super().__init__(max_tiles)
        self.max_tiles = max_tiles


class CannotLikeOwnTemplateError(Exception):
    pass


class CannotFavoriteOwnTemplateError(Exception):
    pass


class CannotCopyOwnTemplateError(Exception):
    pass


class CopyNotAllowedError(Exception):
    pass


class TemplateTooLargeToCopyError(Exception):
    def __init__(self, max_tiles: int, max_tags: int) -> None:
        super().__init__(max_tiles, max_tags)
        self.max_tiles = max_tiles
        self.max_tags = max_tags


class TagLimitReachedError(Exception):
    def __init__(self, max_tags: int) -> None:
        super().__init__(max_tags)
        self.max_tags = max_tags


class OfficialTemplateLockedError(Exception):
    def __init__(self, editor_name: str | None) -> None:
        super().__init__(editor_name)
        self.editor_name = editor_name


class TemplateNotPublishedError(Exception):
    pass
