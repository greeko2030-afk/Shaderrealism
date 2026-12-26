package com.realdepth;

import net.fabricmc.api.ModInitializer;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

public class RealDepth implements ModInitializer {
    public static final String MOD_ID = "realdepth";
    public static final Logger LOGGER = LoggerFactory.getLogger(MOD_ID);

    @Override
    public void onInitialize() {
        ModBlocks.init();
        ModItemGroup.init();
        LOGGER.info("Real Depth loaded");
    }
}
