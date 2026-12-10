## Engine adapter: keeps the clock, passes keys to the Session, and draws what it holds.
## It never decides rules: those live in core/session.gd.
extends Node3D

const GRID := Vector2i(36, 36)  # your call: bigger grids make the dragon feel finer
const CAMERA_OFFSET := Vector3(0, 11, 7.5)  # above and behind the head

# Food vars
const FOOD_PIECE := "lollipop"  # food name
const FOOD_SPIN := 1.6  # value in radians for how fast food rotates

# Settings for menu
const DIFFICULTY_NAMES := ["Easy", "Normal", "Hard"]
const DIFFICULTY_TICK_SECONDS := [0.17, 0.1, 0.06]
const DEFAULT_DIFFICULTY := 1
const MIN_CANDY := 1
const MAX_CANDY := 12
const DEFAULT_CANDY := 3

const SFX := {
	"start": "res://sfx/start.wav",
	"eat": "res://sfx/eat.wav",
	"death": "res://sfx/death.wav",
}
const SFX_VOLUME_DB := -3.0

const DIRECTIONS := {
	"ui_up": Vector2i.UP,
	"ui_down": Vector2i.DOWN,
	"ui_left": Vector2i.LEFT,
	"ui_right": Vector2i.RIGHT,
}

var session := Session.new(GRID, DEFAULT_CANDY)
var meshes := {}  # kit piece name -> Mesh, shared by everything that shows it (Flyweight)
var segments: Array[MeshInstance3D] = []
var candies: Array[MeshInstance3D] = []
var sounds := {}
var score_label := Label.new()
var camera := Camera3D.new()
var menu: CanvasLayer
var candy_label: Label
var _tick_seconds := DIFFICULTY_TICK_SECONDS[DEFAULT_DIFFICULTY]
var _clock := 0.0


func _ready() -> void:
	meshes = Stage.load_kit()
	_build_stage()
	_draw_dragon()
	_build_hud()
	_build_menu()
	_draw_candies()
	_draw_score()
	_load_sounds()


func _load_sounds() -> void:
	for effect in SFX:
		var player := AudioStreamPlayer.new()
		player.stream = load(SFX[effect])
		player.volume_db = SFX_VOLUME_DB
		add_child(player)
		sounds[effect] = player
	session.started.connect(_on_started)
	session.food_eaten.connect(_on_food_eaten)
	session.died.connect(_on_died)


func _on_started() -> void:
	sounds["start"].play()


func _on_food_eaten() -> void:
	sounds["eat"].play()


func _on_died() -> void:
	sounds["death"].play()
	_clock = 0.0
	session.reset()
	menu.visible = true


## Input arrives as events, so even a tap shorter than one frame is never missed.
func _unhandled_input(event: InputEvent) -> void:
	if session.status != Session.State.RUNNING:
		return
	for action in DIRECTIONS:
		if event.is_action_pressed(action):
			session.dragon.turn(DIRECTIONS[action])


func _process(delta: float) -> void:
	if session.status != Session.State.RUNNING:
		_clock = 0.0
		return
	_clock += delta
	while _clock >= _tick_seconds and session.status == Session.State.RUNNING:
		_clock -= _tick_seconds
		session.tick()
		_draw_dragon()
		#create food and score
		_draw_candies()
		_draw_score()
	for candy in candies:
		candy.rotate_y(FOOD_SPIN * delta)  # no rule reads the food's facing
	_follow(delta)


#new function to create a score counter for the food being collected.
func _build_hud() -> void:
	var hud := CanvasLayer.new()
	score_label.add_theme_font_size_override("font_size", 32)
	score_label.add_theme_color_override("font_color", Color("2b2d42"))
	score_label.add_theme_color_override("font_outline_color", Color("ffffff"))
	score_label.add_theme_constant_override("outline_size", 6)
	score_label.position = Vector2(24, 16)
	hud.add_child(score_label)
	add_child(hud)


# Menu


func _build_menu() -> void:
	menu = CanvasLayer.new()
	menu.layer = 10

	var center := CenterContainer.new()
	center.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	menu.add_child(center)

	var panel := PanelContainer.new()
	panel.custom_minimum_size = Vector2(420, 0)
	center.add_child(panel)

	var box := VBoxContainer.new()
	box.add_theme_constant_override("separation", 14)
	panel.add_child(box)

	var title := Label.new()
	title.text = "Candy Collector"
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	box.add_child(title)

	var difficulty_label := Label.new()
	difficulty_label.text = "Difficulty"
	box.add_child(difficulty_label)

	var difficulty := OptionButton.new()
	for difficulty_name in DIFFICULTY_NAMES:
		difficulty.add_item(difficulty_name)
	difficulty.select(DEFAULT_DIFFICULTY)
	difficulty.item_selected.connect(_on_difficulty_selected)
	box.add_child(difficulty)

	candy_label = Label.new()
	candy_label.text = "Candy on the map: %d" % DEFAULT_CANDY
	box.add_child(candy_label)

	var candy_slider := HSlider.new()
	candy_slider.min_value = MIN_CANDY
	candy_slider.max_value = MAX_CANDY
	candy_slider.step = 1
	candy_slider.value = DEFAULT_CANDY
	candy_slider.custom_minimum_size = Vector2(0, 28)
	candy_slider.value_changed.connect(_on_candy_count_changed)
	box.add_child(candy_slider)

	var start := Button.new()
	start.text = "Start"
	start.custom_minimum_size = Vector2(0, 54)
	start.pressed.connect(_on_start_pressed)
	box.add_child(start)

	add_child(menu)
	start.grab_focus()


func _on_difficulty_selected(index: int) -> void:
	_tick_seconds = DIFFICULTY_TICK_SECONDS[index]


func _on_candy_count_changed(value: float) -> void:
	var count := int(value)
	session.set_candy_count(count)
	candy_label.text = "Candy on the map: %d" % count
	_draw_candies()


func _on_start_pressed() -> void:
	menu.visible = false
	menu.get_viewport().gui_release_focus()
	session.start()


## Sky, light, and tiles live in app/stage.gd; the camera follows the head.
func _build_stage() -> void:
	add_child(Stage.new(session.board.tiles, meshes))
	add_child(camera)
	camera.position = _center(session.dragon.body[0]) + CAMERA_OFFSET
	camera.look_at(camera.position - CAMERA_OFFSET)


## Ease toward the head each frame, so the camera glides while the dragon steps.
func _follow(delta: float) -> void:
	var target := _center(session.dragon.body[0]) + CAMERA_OFFSET
	camera.position = camera.position.lerp(target, 1 - exp(-3 * delta))
	camera.look_at(camera.position - CAMERA_OFFSET)


func _draw_dragon() -> void:
	var body := session.dragon.body
	while segments.size() < body.size():
		var segment := MeshInstance3D.new()
		add_child(segment)
		segments.append(segment)
	var placed := Kit.layout(body)
	for i in segments.size():
		var segment := segments[i]
		segment.visible = i < body.size()
		if not segment.visible:
			continue
		var cell := body[i]
		segment.mesh = meshes[Kit.Piece.keys()[placed[i][0]].to_lower()]
		segment.position = _center(cell)
		segment.rotation.y = placed[i][1] * PI / 2


func _center(cell: Vector2i) -> Vector3:
	return Vector3(cell.x + 0.5, 0, cell.y + 0.5)


func _draw_score() -> void:  #prints score
	score_label.text = "Score: %d" % session.score


func _draw_candies() -> void:  #one mesh per candy on the board
	var cells := session.candies
	while candies.size() < cells.size():
		var new_candy := MeshInstance3D.new()
		new_candy.mesh = meshes[FOOD_PIECE]
		add_child(new_candy)
		candies.append(new_candy)
	for i in candies.size():
		var candy := candies[i]
		candy.visible = i < cells.size()
		if candy.visible:
			candy.position = _center(cells[i])
