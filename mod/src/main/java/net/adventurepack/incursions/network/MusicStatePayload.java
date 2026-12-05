package net.adventurepack.incursions.network;

import io.netty.buffer.ByteBuf;
import net.adventurepack.incursions.Incursions;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;

/** Server to client: whether a rift raid (warning or waves) is near this player. */
public record MusicStatePayload(boolean raidNearby) implements CustomPacketPayload {
    public static final Type<MusicStatePayload> TYPE = new Type<>(Incursions.id("music_state"));
    public static final StreamCodec<ByteBuf, MusicStatePayload> STREAM_CODEC =
            ByteBufCodecs.BOOL.map(MusicStatePayload::new, MusicStatePayload::raidNearby);

    @Override
    public Type<? extends CustomPacketPayload> type() {
        return TYPE;
    }
}
