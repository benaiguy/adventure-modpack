package net.adventurepack.incursions.network;

import io.netty.buffer.ByteBuf;
import net.adventurepack.incursions.Incursions;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;

/** Server to client: play a one-shot music sting. Played client-side so the player's volume sliders apply. */
public record MusicCuePayload(int cue) implements CustomPacketPayload {
    public static final int VICTORY = 1;
    public static final int DEFEAT = 2;

    public static final Type<MusicCuePayload> TYPE = new Type<>(Incursions.id("music_cue"));
    public static final StreamCodec<ByteBuf, MusicCuePayload> STREAM_CODEC =
            ByteBufCodecs.VAR_INT.map(MusicCuePayload::new, MusicCuePayload::cue);

    @Override
    public Type<? extends CustomPacketPayload> type() {
        return TYPE;
    }
}
