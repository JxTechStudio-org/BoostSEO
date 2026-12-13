const AdBanner = () => (
    <ins
        className="adsbygoogle"
        style={{ display: 'block' }}
        data-ad-client="ca-pub-2280336108138157"
        data-ad-slot="8237171876"
        data-ad-format="auto"
        data-full-width-responsive="true"
        ref={(el) => {
            if (el) {
                try {
                    (window.adsbygoogle = window.adsbygoogle || []).push({});
                } catch {
                    // AdSense not loaded (e.g. blocked); nothing to do
                }
            }
        }}
    />
);

export default AdBanner;