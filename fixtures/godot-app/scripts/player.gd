class_name Player
extends Node

signal health_changed(value: int)

const MAX_HEALTH := 100
var health := MAX_HEALTH


func take_damage(amount: int) -> void:
	health = clampi(health - amount, 0, MAX_HEALTH)
	health_changed.emit(health)


func heal(amount: int) -> void:
	health = clampi(health + amount, 0, MAX_HEALTH)
	health_changed.emit(health)
