# Design

Fill this in as you go. Your partner, future teammates, and the review bot read it
to learn where your project is headed. Replace each _italic prompt_.

## Target

Creature: Dragon
Food: Candy
Feel: Game is simple, pastel and sweet.

-> New Target

A rainbow catarpillar chasing candy

Body will be randomly colred spheres. 

## Menu choices

Two items from two different groups (see the D4 guide's "The menu" tab).

Art - When Done: Spherical Catarpillar is the player instead of voxel dragon.

Sound - When Done: SFX when food eaten. 

3 sfx ingame, on start, on eat, and on death.


## Words we use

Each word your project uses, what it means, and where it lives in code. A few are
already here from the starter; keep them accurate as you change things.

| Word | Meaning | In code |
| --- | --- | --- |
| cell | one square of the grid | `Vector2i` |
| session | one run at the game, from the first tick until it ends; owns the board and the dragon | `Session` in `core/session.gd` |
| tick | one step of the rules; the dragon moves one cell | `Session.tick()` |
| tile kind | what a cell is made of, such as `floor` or `wall` | `Board.TILES`, `TILES` in `tools/build_art.py` |
| piece | one model in the kit: head, straight, turn, tail | `Kit.Piece`, `PIECES` in `tools/build_art.py` |
| plan | where dragon head will next pass through | `dragon.plan()
| commit | execute dragon movement | `dragon.commit()` |
| State | label for whether game is ready to start, running, or over | `status in session.gd` |
| _word_ | _meaning_ | _where_ |

## Where things live

_Where do the rules live, where does drawing happen, and how does an event get from
one to the other in your project?_

`dragon.gd` - body[]: stores dragon position, _turns[]: queue to store inputted turns, plan(): determines dragon head's next position, commit(): changes dragon position according to planned move.
`session.gd ` - status: State of game; candies, candy_count, set_candy_count(), place_candy(): determines number of and position of candies; session.tick(): checks if head will hit obstacle by calling dragon.plan(), if it will State set to OVER, else move dragon using dragon.commit().
`main.gd` - menu and settings; camera; sfx; directions; _process(): continues calling ticks while the game State is running; score HUD; draw all elements such as dragon, candies, board etc.


## Adding a tile kind

_The steps a teammate would follow, naming your actual files._

## Patterns, and what they bought us

_Each pattern you used on purpose, where it is, and what it made easier (or harder).
Where a SOLID principle explains why it helped (for example, open/closed: a new tile
kind or powerup is added, not edited in), say which one._

## One idea we carried over

_Pick one idea you used earlier this quarter in TypeScript (for example a Command queue,
a core kept apart from the framework, data-driven content, or a boundary gate) and
describe its transfer at three levels:_

- _**The problem:** what goes wrong without it, in any engine or language._
- _**The practice:** what we do about it, the same here as in our TypeScript Demos._
- _**The mechanism:** how Godot, GDScript, or Blender does it, and what changed from
  TypeScript (what got easier, what got harder, what we had to give up)._

## Sources we relied on

Claims about how Godot or Blender behaves, checked against the documentation for the
versions we run (Godot 4.7, Blender 5.2). Add a row when a decision depends on one.

| Claim | Source (link) | How we checked it |
| --- | --- | --- |
| _what the tool does_ | _manual page or source file_ | _what we ran or looked at_ |
