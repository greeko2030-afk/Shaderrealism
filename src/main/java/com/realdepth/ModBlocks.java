package com.realdepth;

import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import java.io.IOException;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.LinkedHashMap;
import java.util.Map;
import net.minecraft.core.Registry;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.Item;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.material.MapColor;

/**
 * Registers every block listed in /realdepth_blocks.json (written by tools/generate_assets.py).
 *
 * Every block is a full cube for collision (1x1x1), but its model contains real relief geometry.
 * noOcclusion() is required so the faces inside pits and grooves receive light properly
 * (otherwise they would render black).
 */
public final class ModBlocks {

    /** All registered blocks in registration order, keyed by path (for example "real_stone"). */
    public static final Map<String, Block> BLOCKS = new LinkedHashMap<>();

    public static void init() {
        try (InputStream in = ModBlocks.class.getResourceAsStream("/realdepth_blocks.json")) {
            if (in == null) {
                throw new IllegalStateException("realdepth_blocks.json is missing from the mod jar");
            }
            JsonObject root = JsonParser.parseReader(new InputStreamReader(in, StandardCharsets.UTF_8)).getAsJsonObject();
            for (JsonElement entry : root.getAsJsonArray("blocks")) {
                register(entry.getAsJsonObject());
            }
        } catch (IOException e) {
            throw new IllegalStateException("Could not read realdepth_blocks.json", e);
        }
        RealDepth.LOGGER.info("Registered {} Real Depth blocks", BLOCKS.size());
    }

    private static void register(JsonObject o) {
        String id = o.get("id").getAsString();

        BlockBehaviour.Properties props = BlockBehaviour.Properties.of()
                .mapColor(mapColor(o.get("map").getAsString()))
                .sound(sound(o.get("sound").getAsString()))
                .noOcclusion();

        if (o.get("unbreakable").getAsBoolean()) {
            props = props.strength(-1.0F, 3600000.0F).noLootTable();
        } else {
            props = props.strength(o.get("hardness").getAsFloat(), o.get("resistance").getAsFloat());
            if (o.get("requires_tool").getAsBoolean()) {
                props = props.requiresCorrectToolForDrops();
            }
        }

        Block block = new Block(props);
        ResourceLocation key = ResourceLocation.fromNamespaceAndPath(RealDepth.MOD_ID, id);
        Registry.register(BuiltInRegistries.BLOCK, key, block);
        Registry.register(BuiltInRegistries.ITEM, key, new BlockItem(block, new Item.Properties()));
        BLOCKS.put(id, block);
    }

    private static SoundType sound(String key) {
        return switch (key) {
            case "deepslate" -> SoundType.DEEPSLATE;
            case "tuff" -> SoundType.TUFF;
            case "calcite" -> SoundType.CALCITE;
            case "dripstone" -> SoundType.DRIPSTONE_BLOCK;
            case "debris" -> SoundType.ANCIENT_DEBRIS;
            case "wood" -> SoundType.WOOD;
            default -> SoundType.STONE;
        };
    }

    private static MapColor mapColor(String key) {
        return switch (key) {
            case "DEEPSLATE" -> MapColor.DEEPSLATE;
            case "TERRACOTTA_WHITE" -> MapColor.TERRACOTTA_WHITE;
            case "TERRACOTTA_GRAY" -> MapColor.TERRACOTTA_GRAY;
            case "TERRACOTTA_BROWN" -> MapColor.TERRACOTTA_BROWN;
            case "DIRT" -> MapColor.DIRT;
            case "QUARTZ" -> MapColor.QUARTZ;
            case "COLOR_BROWN" -> MapColor.COLOR_BROWN;
            case "COLOR_RED" -> MapColor.COLOR_RED;
            case "WOOD" -> MapColor.WOOD;
            default -> MapColor.STONE;
        };
    }

    private ModBlocks() {}
}
