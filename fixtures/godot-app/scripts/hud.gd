extends Label

var shown_health := -1


func show_health(value: int) -> void:
	shown_health = value
	text = "HP %d" % value
