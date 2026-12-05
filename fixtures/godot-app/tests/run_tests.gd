# Run with: godot --headless --script tests/run_tests.gd
extends SceneTree

var failures := 0


func check(name: String, ok: bool) -> void:
	print("%s  %s" % ["PASS" if ok else "FAIL", name])
	if not ok:
		failures += 1


func _init() -> void:
	var player := Player.new()
	player.take_damage(30)
	check("damage lowers health", player.health == 70)
	player.take_damage(500)
	check("health never goes below zero", player.health == 0)
	player.heal(500)
	check("healing stops at the maximum", player.health == Player.MAX_HEALTH)
	player.free()
	print("All checks passed." if failures == 0 else "%d check(s) failed." % failures)
	quit(1 if failures else 0)
