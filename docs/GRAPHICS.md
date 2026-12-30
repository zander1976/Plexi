# One way to the graphics card: Metal, Vulkan and DirectX 12

*29 December 2026. Metal works. The rest is a plan.*

## What a game says

A game should not know which of the three there is. What `examples/quake` says is this, and it is all of it:

```plexi
memory { screen = 256000 byte, packed by field, on gpu }

each screen as dot at i { dot = as_byte(color_of(...)) }        // every dot works out its own color
raylib.picture(screen, across, colors, corner, 1280)            // and there it is
```

There is no device, no queue, no buffer, no pipeline and no shader language. Which memory goes along, when it has to be ready, and what has to wait for what: the compiler already knows, because `each` says that
nobody waits for anybody, and because all memory has a name. In Vulkan and DirectX 12 those are the hundreds of lines where most mistakes are made.

Triangles go the same way. In `examples/quake` all monsters are made flat with one `each`, every square of 16 by 16 dots gets a list of what is in it, and then every dot asks its own list. That is about how a graphics card in a telephone
works too. All of it is Plexi, so it runs on cores without a graphics card, and the picture is the same to the last bit.

## Three doors

Everything below that goes through three doors, and each is small enough to write again for another system:

| Door | What goes through | Now | Next |
|---|---|---|---|
| **1. Work** | "do this for a million rows" | `host/gpu.h`: 5 functions. `host/gpu.m` does them with Metal | the same file for Vulkan, and for DirectX 12 |
| **2. Words** | the work itself, in a language that the card knows | `emit_gpu.py` writes Metal | **SPIR-V, the bytes themselves**, from our language in the middle. Vulkan reads that. Microsoft has said that DirectX will too |
| **3. Show** | this memory is a picture, put it on the screen | `raylib.picture` | the same with a swapchain of Vulkan and of DirectX 12 |

We write the bytes of WebAssembly ourselves already, and SPIR-V is about as hard: a list of simple steps on numbered values, and blocks that fit in each other. So there is no need for LLVM or somebody else's shader compiler,
and it can be written in Plexi (`selfhost/to_spirv.plexi`).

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

- **Is the answer the same to the last bit on every card?** On Apple's it is. In SPIR-V you can ask that numbers are not put together and that very small ones stay, but a card may say no to the second. We round those to 0
  everywhere already, so it can work. Only measuring tells.
- **DirectX 12 can only be tested on Windows**, and there is no Windows version of Plexi at all yet.
- On a Mac, Vulkan runs on top of Metal (MoltenVK). That is good for finding mistakes, and tells nothing about speed.

## The order

1. Write SPIR-V, and check it with the tools of Khronos.
2. `host/gpu_vulkan.c`, tested on this Mac with MoltenVK: all tests of `./plexi test gpu`, and the same picture of Quake.
3. Show it with Vulkan. Then Linux has everything that a Mac has.
4. Windows, and DirectX 12.
5. `covers`, and the contest.
