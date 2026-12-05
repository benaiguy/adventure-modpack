package net.adventurepack.incursions.incursion;

/**
 * Difficulty tiers. Tier 0 is every raid and dungeon exactly as written. Each tier adds about a
 * quarter more mobs and 15% more mob health. A rift keeps the tier it opened at.
 */
public final class Difficulty {
    public static final int MAX_TIER = 10;

    private Difficulty() {}

    /** Mob count for a spawn entry at this tier (+25% per tier, rounded). */
    public static int count(int base, int tier) {
        if (tier <= 0 || base <= 0) return base;
        return base + (base * tier + 2) / 4;
    }

    /** Health multiplier on top of the entry's own. */
    public static float health(int tier) {
        return 1.0F + 0.15F * Math.max(0, tier);
    }
}
