package net.adventurepack.incursions.compat;

import java.lang.reflect.Field;

import net.adventurepack.incursions.Incursions;

/** Helpers for client mixins that guard against crashes in Create screens (see mixin.client). */
public final class CreateScreenGuards {
    private static Field addressBox;
    private static boolean lookupFailed;

    private CreateScreenGuards() {}

    /** True when a Stock Keeper request screen is being closed without init() having built it. */
    public static boolean stockKeeperNeverInitialised(Object screen) {
        Field field = addressBoxField(screen.getClass());
        if (field == null) {
            return false;
        }
        try {
            if (field.get(screen) != null) {
                return false;
            }
        } catch (IllegalAccessException e) {
            return false;
        }
        Incursions.LOGGER.warn("Stock Keeper screen closed before it finished opening (Create bug; see the "
                + "'Failed to handle packet' error above for the real cause). Skipping its close handler "
                + "so the client disconnects instead of crashing.");
        return true;
    }

    private static Field addressBoxField(Class<?> screenClass) {
        if (addressBox == null && !lookupFailed) {
            try {
                addressBox = screenClass.getField("addressBox");
            } catch (NoSuchFieldException e) {
                lookupFailed = true;
                Incursions.LOGGER.warn("Create's Stock Keeper screen has no addressBox field; crash guard disabled.");
            }
        }
        return addressBox;
    }
}
