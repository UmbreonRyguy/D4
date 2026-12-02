extends "res://tests/test_case.gd"


func test_a_tick_moves_the_dragon_head() -> void:
	var session := Session.new(Vector2i(10, 10))
	session.start()
	session.tick()
	assert_eq(session.dragon.body[0], Vector2i(6, 5))


func test_the_dragon_starts_on_open_floor_inside_a_wall() -> void:
	var session := Session.new(Vector2i(10, 10))
	assert_true(session.board.is_solid(Vector2i(0, 0)))
	assert_true(not session.board.is_solid(session.dragon.body[0]))


func test_wall_ends_run() -> void:
	var session := Session.new(Vector2i(10, 10))
	session.candies.clear()
	session.candies.append(Vector2i(1, 1))
	session.start()
	for i in 3:
		session.tick()
	assert_eq(session.dragon.body[0], Vector2i(8, 5))
	assert_eq(session.status, Session.State.RUNNING)
	var before := session.dragon.body.duplicate()
	session.tick()
	assert_eq(session.status, Session.State.OVER)
	assert_eq(session.dragon.body[0], Vector2i(8, 5))
	assert_eq(session.dragon.body, before)
	session.tick()
	assert_eq(session.status, Session.State.OVER)
	assert_eq(session.dragon.body, before)
