## One run at the game: the board and the dragon on it, from the first tick until the
## run ends. Rules that involve more than the dragon (food, score, what the dragon can
## run into) belong here, so Dragon stays about movement and app/ only draws.
class_name Session
extends RefCounted

signal started
signal food_eaten
signal died

enum State { WAITING, RUNNING, OVER }

const FOOD_SEED := 42  #random value for food placement, changed after each round
const DEFAULT_CANDY_COUNT := 3  # candies on the board at once before the player picks

var status: State = State.WAITING
var board: Board
var dragon: Dragon
var candies: Array[Vector2i] = []  #cells that hold candy
var candy_count := DEFAULT_CANDY_COUNT  # how many candies stay on the board
var score := 0
var rng := RandomNumberGenerator.new()


func _init(grid_size: Vector2i, candy_count := DEFAULT_CANDY_COUNT) -> void:
	rng.seed = FOOD_SEED
	board = Board.bordered(grid_size)
	dragon = Dragon.new(grid_size)
	set_candy_count(candy_count)


##start session - set status to RUNNING
func start() -> void:
	if status == State.WAITING:
		status = State.RUNNING
		started.emit()


##reset session - replace dragon, refills candy, set status to WAITING
func reset() -> void:
	if status == State.OVER:
		dragon = Dragon.new(board.size)
		set_candy_count(candy_count)
		score = 0
		status = State.WAITING


#Candy count adjuster
func set_candy_count(count: int) -> void:
	candy_count = maxi(1, count)
	while candies.size() > candy_count:
		candies.pop_back()
	while candies.size() < candy_count:
		candies.append(_place_candy())


## One step of the rules. TODO for D4: food, growth, and collisions with the dragon's
## own body and with solid tiles (board.is_solid). Each needs the dragon and something
## else, which is why they go here rather than in Dragon.tick.
func tick() -> void:
	var tail: Vector2i = dragon.body.back()
	var target: Vector2i = dragon.plan()
	if status != State.RUNNING:
		return
	if board.is_solid(target):
		status = State.OVER
		died.emit()
		print("session ended")
		return
	if target in dragon.body and (target in candies or target != dragon.body.back()):
		status = State.OVER
		died.emit()
		print("session ended")
		return
	dragon.commit()
	if dragon.body[0] in candies:  #grow dragon based on score, replace the eaten candy
		score += 1
		dragon.body.append(tail)
		candies.erase(dragon.body[0])
		candies.append(_place_candy())
		food_eaten.emit()


##find a random free cell that holds neither the dragon nor another candy
func _place_candy() -> Vector2i:
	var free: Array[Vector2i] = []
	for cell: Vector2i in board.tiles:
		if not board.is_solid(cell) and cell not in dragon.body and cell not in candies:
			free.append(cell)
	free.sort()
	assert(not free.is_empty(), "No free cell left for candy: the dragon fills the board")
	return free[rng.randi_range(0, free.size() - 1)]
