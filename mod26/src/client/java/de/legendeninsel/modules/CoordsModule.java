package de.legendeninsel.modules;

import de.legendeninsel.core.Category;
import de.legendeninsel.core.HudModule;
import net.minecraft.core.BlockPos;

public class CoordsModule extends HudModule {
    public CoordsModule() {
        super("coords", "Koordinaten", "Position und Blickrichtung.", Category.INFO, true, 6, 54);
    }

    @Override
    protected String text() {
        if (mc().player == null) return "XYZ: -";
        BlockPos p = mc().player.blockPosition();
        String dir;
        switch (mc().player.getDirection()) {
            case NORTH -> dir = "N";
            case SOUTH -> dir = "S";
            case EAST -> dir = "O";
            case WEST -> dir = "W";
            default -> dir = "?";
        }
        return "XYZ: " + p.getX() + " " + p.getY() + " " + p.getZ() + "  [" + dir + "]";
    }
}
