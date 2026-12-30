# One way to the graphics card: Metal, Vulkan and DirectX 12

*30 December 2026. Metal works, and all the work can go through Vulkan too. Showing the picture with Vulkan, and DirectX 12, are a plan.*

## What a game says

A game should not know which of the three there is. What `examples/quake` says is this, and it is all of it:

```plexi
memory { screen = 256000 byte, packed by field, on gpu }

each screen as dot at i { dot = as_byte(color_of(...)) }        // every dot works out its own color
raylib.picture(screen, across, colors, corner, 1280)            // and there it is
```

A dot in a `picture` is a byte that says which of 256 colors it has, as in 1996. For all colors there is `raylib.photo`: every dot is an int, `red + green * 256 + blue * 65536`, and each of the three goes from 0 to 255.

```plexi
memory { dots = 256000 int, on gpu }
raylib.photo(dots, across, corner, 1280)
```

There is no device, no queue, no buffer, no pipeline and no shader language. Which memory goes along, when it has to be ready, and what has to wait for what: the compiler already knows, because `each` says that
nobody waits for anybody, and because all memory has a name. In Vulkan and DirectX 12 those are the hundreds of lines where most mistakes are made.

Triangles go the same way. In `examples/quake` all monsters are made flat with one `each`, every square of 16 by 16 dots gets a list of what is in it, and then every dot asks its own list. That is about how a graphics card in a telephone
works too. All of it is Plexi, so it runs on cores without a graphics card, and the picture is the same to the last bit.

## Three doors

Everything below that goes through three doors, and each is small enough to write again for another system:

| Door | What goes through | Now | Next |
|---|---|---|---|
| **1. Work** | "do this for a million rows" | `host/gpu.h`: 5 functions. `host/gpu.m` does them with Metal, `host/gpu_vulkan.c` with Vulkan | the same file for DirectX 12 |
| **2. Words** | the work itself, in a language that the card knows | the compiler in Python writes Metal (`emit_gpu.py`). **The one in Plexi writes SPIR-V, the bytes themselves**, from our language in the middle (`selfhost/to_spirv.plexi`). Vulkan reads that. Microsoft has said that DirectX will too | Metal from our own compiler, so it can do all of it |
| **3. Show** | this memory is a picture, put it on the screen | `raylib.picture` | the same with a swapchain of Vulkan and of DirectX 12 |

We write the bytes of WebAssembly ourselves already, and SPIR-V is about as hard: a list of simple steps on numbered values, and blocks that fit in each other. So there is no LLVM and nobody else's shader compiler in it,
and it is written in Plexi.

**A card has only 31 places for memory**, and the new look of Quake reads more memories than that in one go. So with more than 25, the compiler writes down where they all are in one list, and gives the card the list.
Nobody has to know: `each` stays `each`. In Vulkan there are more places on most cards, so our own compiler has no list yet.

## Vulkan, and what it taught us

Two files in Plexi do it. `selfhost/kernels.plexi` reads our language in the middle and finds out which `each` can go to a card, what it needs to know, and which ones can go in one trip. `selfhost/to_spirv.plexi` writes the words.
`./plexi test vulkan` lets programs run on the cores and on the card, and looks if all memory is the same: strange sums with numbers of all sizes, things that go wrong, and all nine levels of Quake. It is, to the last bit.
Every file is also looked at by `spirv-val`, the checker of the people who made SPIR-V.

- **`each` was worth it.** The card needs to know what is new and what is old, who may write where, and what has to wait. In the middle that was all there already, because of what `each` means. Not one word was added to the language.
- **There is no "go to line 7" on a card.** Everything that splits has to come together again. All our jumps come from `when`, `choose` and loops, so that can always be found. One case is hard: two questions with the same `otherwise`.
  Then the card has to remember whether the first half was done.
- **-0 became 0 on a Mac.** If you ask that x * y is not put together with a + behind it, MoltenVK makes x * y + 0 of it, and that is 0 if it was -0. The random sums found that. Now only the + asks, and that is enough.
- **Another test found an old mistake.** `10000000000.0` was wrong in our WebAssembly: the part before the dot did not fit in an int. Two compilers that have to say the same find each other's mistakes.
- **If something is wrong, the card cannot tell.** So it changes nothing, and the cores do it again and say what and where. That was the idea for Metal, and it works here without changes.

To try it on a Mac: get MoltenVK, make a folder with its `include` and `lib` in it, and say `VULKAN_SDK=that/folder ./plexi test vulkan`.

## If somebody wants to say more

Sometimes you want to decide it yourself. Then that is an ordinary layout in Plexi, with something sensible in it if you say nothing. Not built, only an idea:

```
memory { card = graphics }

def start() {
    card.is = vulkan            // or metal, or directx. Nothing: the best one there is
    card.waits = true           // for the screen
}
```

## The triangles of the card itself

A graphics card has a piece of hardware that only fills triangles, and nothing we write can be faster at very many of them. So there will be a contest: our way, against that piece. For the 5,000 or so triangles of
monsters in Quake there is no need. For a million there is. In Plexi it could look like this. Also only an idea:

```
each flats as f covers screen as dot nearest f.near { dot = color_of(f, dot) }
```

"This triangle covers those dots, and the nearest wins." On Metal, Vulkan and DirectX the compiler makes the hardware do it. On the cores it does what we do by hand now.
It would give almost the same picture, and not the same to the last bit: each card decides a bit differently about dots on an edge.

## What we do not know yet

- **Is the answer the same to the last bit on every card?** On Apple's it is, with Metal and with Vulkan. We have not tried another one. Vulkan lets a card be a little off in a / b and in a root. In SPIR-V you can ask that numbers are not put together and that very small ones stay, but a card may say no to the second. We round those to 0
  everywhere already, so it can work. Only measuring tells.
- **DirectX 12 can only be tested on Windows**, and there is no Windows version of Plexi at all yet.
- On a Mac, Vulkan runs on top of Metal (MoltenVK). That is good for finding mistakes, and tells nothing about speed.

## The order

1. Done: write SPIR-V, and check it with the tools of Khronos.
2. Done: `host/gpu_vulkan.c`, tested on this Mac with MoltenVK, and the same picture of Quake.
3. Try it on a computer with Linux and a card of its own. Then everything has to be copied to the card and back, and that has to happen less often than now.
   Show it with Vulkan. Then Linux has everything that a Mac has.
4. Windows, and DirectX 12.
5. `covers`, and the contest.
