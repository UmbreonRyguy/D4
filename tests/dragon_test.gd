extends "res://tests/test_case.gd"


func test_moves_one_cell_per_commit() -> void:
	var dragon := Dragon.new(Vector2i(10, 10), 3)
	dragon.commit()
	assert_eq(dragon.body, [Vector2i(6, 5), Vector2i(5, 5), Vector2i(4, 5)])


func test_reversing_into_the_neck_is_ignored() -> void:
	var dragon := Dragon.new(Vector2i(10, 10))
	dragon.turn(Vector2i.LEFT)
	dragon.commit()
	assert_eq(dragon.heading, Vector2i.RIGHT)


func test_two_quick_turns_apply_on_successive_commits() -> void:
	var dragon := Dragon.new(Vector2i(10, 10))
	dragon.turn(Vector2i.UP)
	dragon.turn(Vector2i.LEFT)
	dragon.commit()
	assert_eq(dragon.heading, Vector2i.UP)
	dragon.commit()
	assert_eq(dragon.heading, Vector2i.LEFT)


func test_plan_doesnt_move_body() -> void:
	var dragon := Dragon.new(Vector2i(10, 10), 3)
	var before := dragon.body.duplicate()
	var planned := dragon.plan()
	assert_eq(planned, Vector2i(6, 5))
	assert_eq(dragon.body, before)
	assert_eq(dragon.heading, Vector2i.RIGHT)


func test_plan_peeks_queued_turn_wo_consuming() -> void:
	var dragon := Dragon.new(Vector2i(10, 10), 3)
	dragon.turn(Vector2i.UP)
	var first := dragon.plan()
	var second := dragon.plan()
	assert_eq(first, Vector2i(5, 4))
	assert_eq(second, Vector2i(5, 4))
	assert_eq(dragon.heading, Vector2i.RIGHT)
	dragon.commit()
	assert_eq(dragon.heading, Vector2i.UP)
	assert_eq(dragon.body[0], Vector2i(5, 4))


func test_commit_lands_according_to_plan() -> void:
	var dragon := Dragon.new(Vector2i(10, 10), 3)
	dragon.turn(Vector2i.UP)
	var planned := dragon.plan()
	dragon.commit()
	assert_eq(dragon.body[0], planned)


func test_plan_returns_wall_cell() -> void:
	var dragon := Dragon.new(Vector2i(10, 10), 3)
	for i in 3:
		dragon.commit()
	assert_eq(dragon.body[0], Vector2i(8, 5))
	var planned := dragon.plan()
	assert_eq(planned, Vector2i(9, 5))


func test_commit_keeps_body_length() -> void:
	var dragon := Dragon.new(Vector2i(10, 10), 3)
	var before := dragon.body.size()
	dragon.commit()
	assert_eq(dragon.body.size(), before)
	assert_eq(dragon.body[0], Vector2i(6, 5))
	assert_eq(dragon.body.back(), Vector2i(4, 5))
