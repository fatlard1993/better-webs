package justfatlard.better_webs;

import justfatlard.pandorical.api.PandoricalApi;
import net.fabricmc.api.ModInitializer;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

public class Main implements ModInitializer {
	public static final String MOD_ID = "better-webs-justfatlard";
	private static final Logger LOGGER = LoggerFactory.getLogger(MOD_ID);

	@Override
	public void onInitialize() {
		if (PandoricalApi.isAvailable()) {
			// The strand models are vanilla's cobweb's, so they live in the minecraft namespace.
			PandoricalApi.content().registerModAssets(MOD_ID);
		}

		ThrownWeb.register();
		SpiderSizes.register();

		LOGGER.info("Loaded");
	}
}
