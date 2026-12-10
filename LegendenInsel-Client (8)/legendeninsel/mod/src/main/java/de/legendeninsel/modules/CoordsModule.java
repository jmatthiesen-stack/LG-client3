package de.legendeninsel.modules;

import de.legendeninsel.core.Category;
import de.legendeninsel.core.HudModule;
import net.minecraft.util.math.BlockPos;

public class CoordsModule extends HudModule {
    public CoordsModule() {
        super("coords", "Koordinaten", "Position und Blickrichtung.", Category.INFO, true, 6, 54);
    }

    @Override
    protected String text() {
        if (mc().player == null) return "XYZ: -";
        BlockPos p = mc().player.getBlockPos();
        String dir;
        switch (mc().player.getHorizontalFacing()) {
            case NORTH: dir = "N"; break;
            case SOUTH: dir = "S"; break;
            case EAST: dir = "O"; break;
            case WEST: dir = "W"; break;
            default: dir = "?"; break;
        }
        return "XYZ: " + p.getX() + " " + p.getY() + " " + p.getZ() + "  [" + dir + "]";
    }
}
