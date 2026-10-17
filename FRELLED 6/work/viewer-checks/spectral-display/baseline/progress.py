"""Brief panel status with diagnostic detail in Blender's system console."""

_last_details = {}


def console(message):
    print('FRELLED:', message, flush=True)


def status(scene, message, detail=None):
    key = scene.as_pointer()
    if scene.frelled.status != message:
        scene.frelled.status = message
        console(message)
        _last_details.pop(key, None)
    if detail and _last_details.get(key) != (message, detail):
        console(detail)
        _last_details[key] = (message, detail)
