
from datetime import datetime, date
from analysis.models import json_safe


def serialize_activity(activity):
    data = json_safe(activity)

    if not isinstance(data, dict):
        data = {"object": data}

    data["raw"] = repr(activity)

    # Campos ?teis para identificar mudan?as, sem presumir
    # que todas as vers?es da biblioteca usam os mesmos nomes.
    data["activity_class"] = type(activity).__name__

    return data
