def events_key_builder(func, namespace: str = "", *, request=None, response=None, args=(), kwargs=None):
    kwargs = kwargs or {}
    return ":".join([
        namespace,
        str(kwargs.get("skip")),
        str(kwargs.get("limit")),
        str(kwargs.get("location")),
    ])