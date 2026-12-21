package de.legendeninsel.plugin.feed;

import javax.imageio.IIOImage;
import javax.imageio.ImageIO;
import javax.imageio.ImageReader;
import javax.imageio.ImageWriteParam;
import javax.imageio.ImageWriter;
import javax.imageio.stream.ImageInputStream;
import javax.imageio.stream.MemoryCacheImageOutputStream;
import java.awt.Color;
import java.awt.Graphics2D;
import java.awt.RenderingHints;
import java.awt.image.BufferedImage;
import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.util.Iterator;

/** Hochgeladene Bilder pruefen und neu kodieren: entfernt Metadaten (z. B. GPS), begrenzt Groesse. */
public final class FeedImages {
    public static final int MAX_EDGE = 1280;
    private static final long MAX_PIXELS = 40_000_000L;

    private FeedImages() {}

    /** Liefert ein sauberes JPEG oder wirft FeedException(400). */
    public static byte[] clean(byte[] raw) {
        try (ImageInputStream in = ImageIO.createImageInputStream(new ByteArrayInputStream(raw))) {
            Iterator<ImageReader> it = ImageIO.getImageReaders(in);
            if (!it.hasNext()) throw new FeedException(400, "Das ist kein Bild (JPEG oder PNG).");
            ImageReader reader = it.next();
            String fmt = reader.getFormatName().toLowerCase();
            if (!(fmt.contains("jpeg") || fmt.contains("jpg") || fmt.contains("png"))) {
                throw new FeedException(400, "Nur JPEG und PNG sind erlaubt.");
            }
            reader.setInput(in, true, true);
            long w = reader.getWidth(0), h = reader.getHeight(0);
            if (w < 1 || h < 1 || w * h > MAX_PIXELS) throw new FeedException(400, "Das Bild ist zu gross.");
            BufferedImage src = reader.read(0);
            reader.dispose();
            if (src == null) throw new FeedException(400, "Das Bild konnte nicht gelesen werden.");
            double scale = Math.min(1.0, MAX_EDGE / (double) Math.max(src.getWidth(), src.getHeight()));
            int nw = Math.max(1, (int) Math.round(src.getWidth() * scale));
            int nh = Math.max(1, (int) Math.round(src.getHeight() * scale));
            BufferedImage out = new BufferedImage(nw, nh, BufferedImage.TYPE_INT_RGB);
            Graphics2D g = out.createGraphics();
            g.setColor(Color.BLACK);
            g.fillRect(0, 0, nw, nh);
            g.setRenderingHint(RenderingHints.KEY_INTERPOLATION, RenderingHints.VALUE_INTERPOLATION_BILINEAR);
            g.drawImage(src, 0, 0, nw, nh, null);
            g.dispose();
            return jpeg(out);
        } catch (IOException | RuntimeException e) {
            if (e instanceof FeedException fe) throw fe;
            throw new FeedException(400, "Das Bild konnte nicht gelesen werden.");
        }
    }

    private static byte[] jpeg(BufferedImage img) throws IOException {
        ImageWriter w = ImageIO.getImageWritersByFormatName("jpeg").next();
        ImageWriteParam p = w.getDefaultWriteParam();
        p.setCompressionMode(ImageWriteParam.MODE_EXPLICIT);
        p.setCompressionQuality(0.82f);
        ByteArrayOutputStream bos = new ByteArrayOutputStream();
        try (MemoryCacheImageOutputStream os = new MemoryCacheImageOutputStream(bos)) {
            w.setOutput(os);
            w.write(null, new IIOImage(img, null, null), p);   // keine Metadaten
        } finally {
            w.dispose();
        }
        return bos.toByteArray();
    }
}
