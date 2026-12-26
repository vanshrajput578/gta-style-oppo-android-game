extends SceneTree
func _initialize(): (func(): root.add_child(load("res://tools/bot_node.gd").new())).call_deferred()
