package justfatlard.better_webs;

import justfatlard.pandorical.api.PandoricalApi;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.core.particles.ItemParticleOption;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.protocol.Packet;
import net.minecraft.network.protocol.game.ClientGamePacketListener;
import net.minecraft.network.protocol.game.ClientboundBundlePacket;
import net.minecraft.network.protocol.game.ClientboundLevelParticlesPacket;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.RandomSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.Vec3;

import java.util.ArrayList;
import java.util.List;

/**
 * What a spider's silk looks like on its way somewhere: strands drawn as a fine line of dust, and
 * puffs of cobweb. All of it is vanilla particles, so every player sees it; the spider's own
 * movements, played through Pandorical, only those who have it.
 */
public final class Silk {
	public static final String THROW_ANIMATION = Main.MOD_ID + ":web_throw";
	public static final String SPIN_ANIMATION = Main.MOD_ID + ":web_spin";

	private static final DustParticleOptions STRAND = new DustParticleOptions(0xF4F7F7, 0.6F);
	private static final ItemParticleOption PUFF = new ItemParticleOption(ParticleTypes.ITEM, Items.COBWEB);

	/** Dust every this many blocks along a strand: close enough to read as a line, not a dotted one. */
	private static final double STRAND_STEP = 0.12;

	private Silk() {}

	/** Where silk comes from: the tip of the abdomen, behind and above the spider's middle. */
	public static Vec3 spinnerets(Entity spider) {
		double size = spider.getBbWidth() / 1.4;
		Vec3 back = Vec3.directionFromRotation(0, spider.getYRot()).scale(-0.75 * size);
		return spider.position().add(back).add(0, spider.getBbHeight() * 0.7, 0);
	}

	/** How near a player has to be to see a mote, as vanilla's own particle range. */
	private static final double SEEN_WITHIN = 32.0;

	/** Comfortably under the most a bundle may carry. */
	private static final int MOST_PER_BUNDLE = 1024;

	/**
	 * A strand, sent to each player near enough to see it as one bundle rather than a packet a
	 * mote: a long strand is a hundred-odd motes, and it is drawn again tick after tick while a
	 * web is in flight.
	 */
	public static void strand(ServerLevel level, Vec3 from, Vec3 to) {
		double length = from.distanceTo(to);
		int steps = Math.max(2, (int) (length / STRAND_STEP));
		for (ServerPlayer player : level.players()) {
			List<Packet<? super ClientGamePacketListener>> motes = new ArrayList<>();
			for (int i = 0; i <= steps; i++) {
				Vec3 at = from.lerp(to, (double) i / steps);
				if (!player.position().closerThan(at, SEEN_WITHIN)) continue;
				motes.add(new ClientboundLevelParticlesPacket(STRAND, false, false, at.x, at.y, at.z, 0F, 0F, 0F, 0F, 1));
				if (motes.size() >= MOST_PER_BUNDLE) {
					player.connection.send(new ClientboundBundlePacket(motes));
					motes = new ArrayList<>();
				}
			}
			if (!motes.isEmpty()) player.connection.send(new ClientboundBundlePacket(motes));
		}
	}

	public static void puff(ServerLevel level, Vec3 at, int count, double spread) {
		level.sendParticles(PUFF, at.x, at.y, at.z, count, spread, spread, spread, 0.02);
	}

	/** A point on the face of a block beside a spot, a little off its middle, for a strand to land on. */
	public static Vec3 anchor(BlockPos spot, Direction side, RandomSource random) {
		Vec3 centre = Vec3.atCenterOf(spot).add(new Vec3(side.getStepX(), side.getStepY(), side.getStepZ()).scale(0.5));
		double u = (random.nextDouble() - 0.5) * 0.7;
		double v = (random.nextDouble() - 0.5) * 0.7;
		return switch (side.getAxis()) {
			case X -> centre.add(0, u, v);
			case Y -> centre.add(u, 0, v);
			case Z -> centre.add(u, v, 0);
		};
	}

	/**
	 * One strand of a web being spun: from the spinnerets to one of the faces the web will hang from,
	 * then on into the middle of the spot, landing with a soft sound.
	 */
	public static void spinStrand(ServerLevel level, Entity spider, BlockPos spot) {
		List<Direction> holds = new ArrayList<>();
		for (Direction side : Direction.values()) {
			BlockPos beside = spot.relative(side);
			BlockState state = level.getBlockState(beside);
			if (state.is(Blocks.COBWEB) || !state.getCollisionShape(level, beside).isEmpty()) holds.add(side);
		}
		if (holds.isEmpty()) return;
		RandomSource random = level.getRandom();
		Vec3 anchor = anchor(spot, holds.get(random.nextInt(holds.size())), random);
		strand(level, spinnerets(spider), anchor);
		strand(level, anchor, Vec3.atCenterOf(spot));
		level.playSound(null, spot, SoundEvents.COBWEB.stepSound().orElseThrow().value(), SoundSource.HOSTILE, 0.4F, 1.4F + random.nextFloat() * 0.3F);
	}

	public static void animate(Entity spider, String animation, boolean looping) {
		if (PandoricalApi.isAvailable()) PandoricalApi.animations().play(spider, animation, looping);
	}

	public static void stopAnimating(Entity spider) {
		if (PandoricalApi.isAvailable()) PandoricalApi.animations().stop(spider);
	}
}
