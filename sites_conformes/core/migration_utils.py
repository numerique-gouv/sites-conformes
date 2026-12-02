"""Helpers shared by the migrations of several apps."""


def without_swapped_relations(operations: list, app_label: str, model_name: str, through_models: tuple, fields: tuple):
    """
    Migration operations for a project that swapped ``app_label.model_name`` out: drop those on its
    ``through_models`` and on its relation ``fields``, which the project declares on its own model.
    Returns the operations untouched when the shipped model is in use.
    """
    import swapper
    from django.db.migrations import SeparateDatabaseAndState

    if not swapper.is_swapped(app_label, model_name):
        return operations

    page = model_name.lower()
    kept = []
    for operation in operations:
        if isinstance(operation, SeparateDatabaseAndState):
            operation.state_operations = without_swapped_relations(
                operation.state_operations, app_label, model_name, through_models, fields
            )
            operation.database_operations = without_swapped_relations(
                operation.database_operations, app_label, model_name, through_models, fields
            )
            kept.append(operation)
            continue
        # CreateModel and the like name their model ``name``; field operations ``model_name`` (and the field ``name``)
        model = getattr(operation, "model_name", None)
        name = getattr(operation, "name", "")
        if model is None:
            if name.lower() in through_models:
                continue
            if name.lower() == page and hasattr(operation, "fields"):
                operation.fields = [field for field in operation.fields if field[0] not in fields]
        elif model.lower() in through_models:
            continue
        elif model.lower() == page and (name in fields or getattr(operation, "old_name", None) in fields):
            continue
        kept.append(operation)
    return kept
