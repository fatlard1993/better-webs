# Better Webs

<a href="https://fatlard1993.github.io/ender-index/mod/github/fatlard1993/better-webs"><img src="https://fatlard1993.github.io/ender-index/badge.svg" alt="Get it on ender index"></a>

Cobwebs hang from what holds them, and spiders use their silk: now and then one throws a web at what it is hunting, or spins a new one somewhere dark.

![A stone brick room webbed the way spiders leave one: a tangled sheet along the wall frayed at its lower edge, a run of sheet along the foot of the wall, an orb web between two dark oak pillars and another across the window](screenshots/webs-room.jpg)

## What changes

- **A web is drawn strung between what holds it**, a wall, a floor, a ceiling, a fence post or more web, where vanilla draws every cobweb as the same cross.
- **A spider throws webs.** Now and then one chasing something five to fourteen blocks off rears back, and that is the warning: half a second to step aside. The web it leaves comes apart by itself five seconds later.
- **A spider spins webs** somewhere dark, and stops once there are eight webs within four blocks, so a cave gets webbed, not filled.
- **Spiders come in sizes**, and about one spider in twenty five is a big one.

Cave spiders do both.

## Learn more

- [Webs that hang where they are](docs/webs.md): how a web is drawn from what holds it, from orb webs across a doorway to frayed strands hanging from a ceiling.
- [Spiders](docs/spiders.md): throwing a web, spinning one, and the sizes spiders come in.

## For server owners

### Pandorical

Better Webs runs server-side, and needs [Fabric API](https://modrinth.com/mod/fabric-api) and [Pandorical](https://github.com/fatlard1993/pandorical) there: the server will not load it without them. The spiders are the server's alone, so everyone meets them; a thrown web flies as a snowball wearing a cobweb, so every client sees it.

**The Pandorical mod must be installed client-side** to see the strung webs and the spiders rearing and spinning. Without it a client sees vanilla's cobwebs and a spider that throws without moving, though the silk, the strands and the sounds are the same for everyone: no new blocks are added.

### Game rules

With the `mob_griefing` game rule off, spiders spin nothing, and a thrown web leaves no block: it slows whoever it hits for three seconds instead.

### Development

The map of the source and the art pipeline are in [DEVELOPMENT.md](DEVELOPMENT.md).

### License

MIT, see [LICENSE](LICENSE).
