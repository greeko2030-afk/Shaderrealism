package com.realdepth;

import net.fabricmc.fabric.api.itemgroup.v1.FabricItemGroup;
import net.minecraft.core.Registry;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.item.CreativeModeTab;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.Block;

public final class ModItemGroup {

    public static final CreativeModeTab TAB = FabricItemGroup.builder()
            .title(Component.translatable("itemGroup.realdepth.main"))
            .icon(() -> new ItemStack(ModBlocks.BLOCKS.get("real_stone")))
            .displayItems((params, output) -> {
                for (Block block : ModBlocks.BLOCKS.values()) {
                    output.accept(block);
                }
            })
            .build();

    public static void init() {
        Registry.register(BuiltInRegistries.CREATIVE_MODE_TAB,
                ResourceLocation.fromNamespaceAndPath(RealDepth.MOD_ID, "main"), TAB);
    }

    private ModItemGroup() {}
}
