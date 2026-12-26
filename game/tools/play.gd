extends SceneTree
# starts the command driver once autoloads and class names exist
func _initialize(): (func(): root.add_child(load("res://tools/driver_cli.gd").new())).call_deferred()
