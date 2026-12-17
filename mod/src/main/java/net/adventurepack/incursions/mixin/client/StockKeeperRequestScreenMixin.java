package net.adventurepack.incursions.mixin.client;

import net.adventurepack.incursions.compat.CreateScreenGuards;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Pseudo;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/**
 * Create 6.0.10 bug: if opening a Stock Keeper's request screen fails part-way through init(),
 * Minecraft drops the connection ("Network Protocol Error") and, while switching to the
 * disconnect screen, calls removed() on the half-built screen. removed() reads addressBox, which
 * was never created, and the whole client crashes. Skipping removed() for a screen that never
 * finished init() turns that crash into the plain disconnect it should have been.
 *
 * Pseudo so the mixin is simply skipped if Create is absent or renames the class.
 */
@Pseudo
@Mixin(targets = "com.simibubi.create.content.logistics.stockTicker.StockKeeperRequestScreen")
public abstract class StockKeeperRequestScreenMixin {

    @Inject(method = "removed()V", at = @At("HEAD"), cancellable = true, require = 0)
    private void incursions$skipRemovedIfNeverInitialised(CallbackInfo ci) {
        if (CreateScreenGuards.stockKeeperNeverInitialised(this)) {
            ci.cancel();
        }
    }
}
