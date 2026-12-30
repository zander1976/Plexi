# The list

What we are working on, in order. Ticked means: built, tested, and saved in git. Something new in the language is only done when both compilers know it, unless it says otherwise.

- [x] 1. Bits as words: `has`, `with`, `without`
- [x] 2. Tables in the source: `table states of state { ... }`
- [x] 3. Take the last one off a row: `take last of waiting as here { } otherwise { }`
- [x] 4. A picture from memory on the screen: `raylib.picture`. Python only, our own compiler cannot build games yet
- [x] 5. A room of our own, `examples/cellar`: each column of the screen asks for its wall
- [x] 6. Monsters in the cellar: a table of states, all thinking at once, and sound that spreads
- [x] 7. Two players and a tape in the cellar
- [x] 8. Our own compiler learns what the cellar needs. It builds the whole game now, the same to the last bit: `./plexi selfhost play examples/cellar`
- [x] 9. Ants: `spill 1 into ground.here`, many add to the same place and the order does not matter
- [x] 10. The slow and timing tests, when the computer is quiet. Measure WebAssembly again, and refresh `contest/RESULTS.md`
- [x] 12. Constants belong to a file, like memory does. Now all files share one set of names, so `lens` in the cellar was "already taken" by a function in `packages/space`. Same for the names of rows
- [x] 11. The tutorial and reference say for each part: what it is, what it is meant for, and what to take with you to other languages

Next: an engine like Quake, all in Plexi. Why and how is in [ENGINE.md](ENGINE.md).

- [ ] 13. A room that is really 3D: every dot asks for its wall, against triangles on the graphics card
- [ ] 14. Pictures on the walls, and light worked out before
- [ ] 15. Know what you can see from where
- [ ] 16. Walk, jump, fall and bump
- [ ] 17. Monsters and weapons, and a bot that tests them
- [ ] 18. Go back in time, for more players over a bad network
- [ ] 19. Light that moves, with shadows
- [ ] 20. Real levels, in a repository of its own
- [ ] 21. An experiment with the NPU

Waits for Ben: a licence, and putting the games online.
