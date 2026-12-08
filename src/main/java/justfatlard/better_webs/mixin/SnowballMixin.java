package justfatlard.better_webs.mixin;

import justfatlard.better_webs.ThrownWeb;
import net.minecraft.world.entity.projectile.throwableitemprojectile.Snowball;
import net.minecraft.world.entity.projectile.throwableitemprojectile.ThrowableBallProjectile;
import net.minecraft.world.phys.HitResult;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/**
 * A thrown web lands as a web, not as a snowball: no knock back, nothing a snowball would set off.
 * The snowball's {@code onHit} lives on {@link ThrowableBallProjectile}, which it shares with
 * other thrown balls, so only a snowball carrying a web is caught.
 */
@Mixin(ThrowableBallProjectile.class)
public abstract class SnowballMixin {
	@Inject(method = "onHit", at = @At("HEAD"), cancellable = true)
	private void betterwebs$landAsWeb(HitResult hit, CallbackInfo ci) {
		if (!((Object) this instanceof Snowball self) || !ThrownWeb.is(self)) return;
		ThrownWeb.land(self, hit);
		ci.cancel();
	}
}
