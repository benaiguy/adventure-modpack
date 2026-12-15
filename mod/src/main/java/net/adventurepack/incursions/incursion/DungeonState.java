package net.adventurepack.incursions.incursion;

import java.util.HashMap;
import java.util.HashSet;
import java.util.Map;
import java.util.Set;
import java.util.UUID;
import net.minecraft.core.BlockPos;

/**
 * Short-lived dungeon puzzle and boss state (edges, timers, hit counts). Not saved: after a restart a
 * puzzle starts its current attempt over, which is harmless. Lasting progress (flags, opened gates,
 * cleared fights, secrets) lives on {@link Incursion} and is saved.
 */
final class DungeonState {
    /** Gates and triggers: ticks their condition has held, whether it held last check, and cooldowns. */
    final Map<String, Integer> gateHeld = new HashMap<>();
    final Set<String> gateWasTrue = new HashSet<>();
    final Map<String, Long> gateCooldown = new HashMap<>();
    /** Sequences: steps done so far, and which steps held last check. */
    final Map<String, Integer> seqProgress = new HashMap<>();
    final Map<String, boolean[]> seqWas = new HashMap<>();
    /** Blocks players struck or used lately: structure-relative position -> game time. */
    final Map<BlockPos, Long> touched = new HashMap<>();
    /** Hits taken so far by a breakable group or a spawner (key "spawner@x,y,z"). */
    final Map<String, Integer> breakHits = new HashMap<>();
    /** Bosses: open until this game time (shield with a window), shield condition last check, hits taken. */
    final Map<String, Long> exposedUntil = new HashMap<>();
    final Set<String> shieldWas = new HashSet<>();
    final Set<String> exposed = new HashSet<>();
    final Map<String, boolean[]> hazardWas = new HashMap<>();
    final Map<String, Integer> hitsTaken = new HashMap<>();
    final Map<String, Long> abilityNext = new HashMap<>();
    /** Game time of a boss's last hit, so one boulder of many blocks counts once. */
    final Map<String, Long> lastHitAt = new HashMap<>();
    final Map<String, Integer> perchPoint = new HashMap<>();
    /**
     * Falling blocks dropped by actions, so a boss with "crush" can be hit by them, and so a block that
     * misses shatters where it lands instead of piling up (a boulder that hangs again would leave a twin).
     */
    final Map<UUID, Dropped> falling = new HashMap<>();

    /** A dropped block: what it is and the last cell it was seen in. */
    static final class Dropped {
        final net.minecraft.world.level.block.state.BlockState state;
        BlockPos last;

        Dropped(net.minecraft.world.level.block.state.BlockState state, BlockPos last) {
            this.state = state;
            this.last = last;
        }
    }
    /** Last time a shielded boss made its "clang", so it doesn't spam. */
    long shieldSoundAt;

    void clear() {
        gateHeld.clear();
        gateWasTrue.clear();
        gateCooldown.clear();
        seqProgress.clear();
        seqWas.clear();
        touched.clear();
        breakHits.clear();
        exposedUntil.clear();
        shieldWas.clear();
        exposed.clear();
        hazardWas.clear();
        hitsTaken.clear();
        abilityNext.clear();
        lastHitAt.clear();
        perchPoint.clear();
        falling.clear();
        shieldSoundAt = 0;
    }

    /** Forgets one encounter's boss state (it was cleared or reset). */
    void clearBoss(String encounter) {
        exposedUntil.remove(encounter);
        shieldWas.remove(encounter);
        exposed.remove(encounter);
        hazardWas.remove(encounter);
        hitsTaken.remove(encounter);
        lastHitAt.remove(encounter);
        perchPoint.remove(encounter);
        abilityNext.keySet().removeIf(k -> k.startsWith(encounter + "#"));
    }
}
