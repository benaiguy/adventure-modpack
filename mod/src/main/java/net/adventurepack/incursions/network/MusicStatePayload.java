package net.adventurepack.incursions.network;

import io.netty.buffer.ByteBuf;
import net.adventurepack.incursions.Incursions;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;

/** Server to client: which raid phase is near this player, or a dungeon boss fight (see the constants). */
public record MusicStatePayload(int state) implements CustomPacketPayload {
    public static final int NONE = 0;
    public static final int COUNTDOWN = 1;
    public static final int COMBAT = 2;
    /** In a dungeon while a boss encounter is being fought. */
    public static final int BOSS = 3;

    public static final Type<MusicStatePayload> TYPE = new Type<>(Incursions.id("music_state"));
    public static final StreamCodec<ByteBuf, MusicStatePayload> STREAM_CODEC =
            ByteBufCodecs.VAR_INT.map(MusicStatePayload::new, MusicStatePayload::state);

    @Override
    public Type<? extends CustomPacketPayload> type() {
        return TYPE;
    }
}
