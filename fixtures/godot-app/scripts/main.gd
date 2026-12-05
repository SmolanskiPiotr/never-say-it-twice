extends Node

@onready var player: Player = $Player
@onready var hud: Label = $HUD


func _ready() -> void:
	player.health_changed.connect(hud.show_health)
