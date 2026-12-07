package net.adventurepack.incursions.network;

import io.netty.buffer.ByteBuf;
import net.adventurepack.incursions.Incursions;
import net.minecraft.core.BlockPos;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;

/**
 * Client to server: the player swung at a decorated pot inside the rift. Sent by the client because
 * adventure mode (and a sword in creative) never starts breaking a block, so the server hears nothing.
 * The server checks reach and the block before smashing it (see {@link net.adventurepack.incursions.incursion.DungeonPots}).
 */
public record SmashPotPayload(BlockPos pos) implements CustomPacketPayload {
    public static final Type<SmashPotPayload> TYPE = new Type<>(Incursions.id("smash_pot"));
    public static final StreamCodec<ByteBuf, SmashPotPayload> STREAM_CODEC =
            BlockPos.STREAM_CODEC.map(SmashPotPayload::new, SmashPotPayload::pos);

    @Override
    public Type<? extends CustomPacketPayload> type() {
        return TYPE;
    }
}
