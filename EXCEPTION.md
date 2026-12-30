# What you make with Plexi is yours

Plexi is under the GNU General Public License, version 2 or later: see [LICENSE](LICENSE). A program that you build with it has some of Plexi inside. So there is this exception:

> As a special exception, the copyright holders of Plexi give you permission to combine the Runtime Parts with your own program, by compiling, linking or copying
> them into it, and to give away the result under terms of your choice, without the result being covered by the GNU General Public License because of the Runtime Parts.
>
> The Runtime Parts are: the C, Objective-C, Metal, JavaScript and HTML code that a Plexi compiler writes or adds to a program, and the files in `python/compiler/*.c`, `host/`, `selfhost/runtime.h`,
> `selfhost/host.js` and `packages/`.
>
> This exception does not cover the compilers and tools themselves, or anything in `examples/`. It does not change any other reason why a program could be covered by the GNU General Public License.
> If you change the Runtime Parts, you may extend this exception to your version, but you do not have to.

In short:

- **Your own game**: any licence you like, also closed, also for money.
- **A changed Plexi compiler** that you give away: GPL.
- **A game that begins as one of our examples**: GPL. `examples/quake` also has the work of id Software in it, and only they could make an exception for that.

This was written by people who are not lawyers. It follows the exceptions that GCC and Bison have had for a long time.
