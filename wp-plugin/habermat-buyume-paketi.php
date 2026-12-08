<?php
/**
 * Plugin Name: Habermat SEO, Keşfet, AdSense Gelir & Yardım Robotu Paketi
 * Plugin URI: https://www.habermat.com/
 * Description: Habermat.com v2.0 Gelir & Keşfet Hızlandırıcı: Google News Sitemap (/news-sitemap.xml), WebSub/PubSubHubbub & IndexNow anlık bildirim, Yoast @graph tamiri + tam NewsArticle/FAQPage/JobPosting Schema, zorunlu og:image & max-image-preview:large garantisi, CLS korumalı Akıllı AdSense Yerleşim Motoru (ca-pub-3150747787956246), dinamik /ads.txt desteği, Keşfet Trafik Çarpanı (Mobil Yapışkan Sıradaki Haber + İlgili Haber Kartı) ve Yardım Sorgulama Robotu ([habermat_yardim_robotu]).
 * Version: 2.0.0
 * Author: Habermat Teknik Ekibi
 * Text Domain: habermat-booster
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

class Habermat_Buyume_Paketi {

	const VERSION              = '2.0.0';
	const OPTION_KEY           = 'habermat_adsense_discover_settings';
	const DEFAULT_ADSENSE_PUB  = 'ca-pub-3150747787956246';
	const DEFAULT_AD_SLOT      = '9753353044';
	const DEFAULT_INDEXNOW_KEY = 'habermat2026indexnow8f4a2c9e1b7d';

	/**
	 * @var int|null
	 */
	private $head_ob_level = null;

	/**
	 * @var bool
	 */
	private $yoast_newsarticle_upgraded = false;

	/**
	 * @var bool
	 */
	private $hero_size_upgraded = false;

	/**
	 * @var bool
	 */
	private $hero_attrs_upgraded = false;

	/**
	 * @var array|null
	 */
	private $cached_related_posts = null;

	public function __construct() {
		// 1. Sanal Dosyalar: /news-sitemap.xml, /ads.txt (yedek/dinamik) ve /{indexnow-key}.txt + robots.txt
		add_action( 'init', array( $this, 'handle_virtual_files_and_news_sitemap' ), 1 );
		add_filter( 'robots_txt', array( $this, 'append_news_sitemap_to_robots' ), 20, 2 );

		// 2. Tarama Bütçesi Kalkanı: ekstra etiket/yorum feed'lerini temizle (Ana /feed/ korunur!)
		add_action( 'init', array( $this, 'clean_head_feed_bloat' ), 20 );
		add_action( 'template_redirect', array( $this, 'protect_crawl_budget_headers' ), 1 );

		// 3. RSS (/feed/) Google Keşfet & Google News Güçlendirici: WebSub Hub + 1200x675 <media:content>
		add_action( 'rss2_ns', array( $this, 'add_rss_media_namespace' ) );
		add_action( 'rss2_head', array( $this, 'add_websub_hub_links_to_feed' ) );
		add_action( 'atom_head', array( $this, 'add_websub_hub_links_to_feed' ) );
		add_action( 'rss2_item', array( $this, 'add_featured_image_to_rss_item' ) );
		add_action( 'transition_post_status', array( $this, 'ping_websub_and_indexnow_on_publish' ), 20, 3 );

		// 4. Google Keşfet Zorunlu Meta (max-image-preview:large, og:image 1200x675, twitter:image, article:modified_time) + Tekil adsbygoogle.js
		add_filter( 'wp_robots', array( $this, 'enforce_discover_wp_robots' ), 99 );
		add_filter( 'wpseo_robots', array( $this, 'enforce_discover_yoast_robots' ), 99 );
		add_filter( 'wpseo_opengraph_image', array( $this, 'fallback_yoast_social_image' ), 99 );
		add_filter( 'wpseo_twitter_image', array( $this, 'fallback_yoast_social_image' ), 99 );
		add_action( 'wp_head', array( $this, 'start_head_optimizer_buffer' ), 0 );
		add_action( 'wp_head', array( $this, 'finish_head_optimizer_buffer' ), 99999 );

		// 5. LiteSpeed Cache / Autoptimize JS Koruma Filtreleri (adsbygoogle.js asla bozulmasın)
		add_filter( 'litespeed_optimize_js_excludes', array( $this, 'exclude_adsense_from_litespeed' ) );
		add_filter( 'litespeed_optm_js_defer_exc', array( $this, 'exclude_adsense_from_litespeed' ) );
		add_filter( 'litespeed_optm_gm_js_exc', array( $this, 'exclude_adsense_from_litespeed' ) );

		// 6. Yoast @graph Tamiri (bozuk `false` elemanı temizliği + NewsArticle & dateModified yükseltmesi) + Yedek NewsArticle/FAQPage/JobPosting Schema
		add_filter( 'wpseo_schema_graph', array( $this, 'repair_yoast_schema_graph_for_discover' ), 99, 2 );
		add_action( 'wp_head', array( $this, 'output_discover_newsarticle_and_faq_schema' ), 35 );

		// 7. LCP Kapak Görseli Hızlandırıcı (1024x576 -> 1200x675 full + fetchpriority="high")
		add_filter( 'post_thumbnail_size', array( $this, 'upgrade_hero_thumbnail_to_full_1200' ), 20, 2 );
		add_filter( 'wp_get_attachment_image_attributes', array( $this, 'enhance_lcp_hero_image_attributes' ), 20, 3 );

		// 8. Google İş İlanları (JobPosting Schema) Metabox & Çıktısı
		add_action( 'add_meta_boxes', array( $this, 'register_job_posting_metabox' ) );
		add_action( 'save_post_post', array( $this, 'save_job_posting_metabox' ) );
		add_action( 'wp_head', array( $this, 'output_job_posting_schema' ), 36 );

		// 9. YMYL E-E-A-T Resmi Başvuru & Yardım Robotu Kutusu (Yazı Sonu - Priority 25)
		add_filter( 'the_content', array( $this, 'append_ymyl_trust_and_tool_box' ), 25 );

		// 10. Akıllı AdSense Gelir Dağıtım Motoru & Yazı İçi İlgili Haber Kartı (Ad Inserter 99999 sonrası -> Priority 999999)
		add_filter( 'the_content', array( $this, 'distribute_smart_adsense_and_related_cards' ), 999999 );

		// 11. Keşfet Trafik Çarpanı: Mobil Yapışkan "🔥 Sıradaki Önemli Destek Haberi" Okuma Çubuğu
		add_action( 'wp_footer', array( $this, 'output_sticky_next_article_bar' ), 40 );

		// 12. İnteraktif Devlet & Belediye Yardımı Hak Sahipliği Sorgulama Robotu Shortcode
		add_shortcode( 'habermat_yardim_robotu', array( $this, 'render_aid_calculator_shortcode' ) );

		// 13. WP Admin -> Ayarlar -> Habermat AdSense & Keşfet Yönetim Paneli + Merkez Sayfa Kontrolü
		add_action( 'admin_init', array( $this, 'ensure_tool_page_and_register_settings' ) );
		add_action( 'admin_menu', array( $this, 'register_admin_settings_menu' ) );
		add_filter( 'plugin_action_links_' . plugin_basename( __FILE__ ), array( $this, 'add_plugin_settings_action_link' ) );
	}

	/**
	 * Varsayılan ayarlarla birleştirilmiş eklenti yapılandırmasını döndürür
	 */
	public function get_settings() {
		$defaults = array(
			'adsense_enabled'     => '1',
			'adsense_client'      => self::DEFAULT_ADSENSE_PUB,
			'slot_after_intro'    => self::DEFAULT_AD_SLOT,
			'slot_before_table'   => self::DEFAULT_AD_SLOT,
			'slot_before_faq'     => self::DEFAULT_AD_SLOT,
			'slot_before_cta'     => self::DEFAULT_AD_SLOT,
			'clean_stacked_ads'   => '1',
			'ads_txt_enabled'     => '1',
			'sticky_next_enabled' => '1',
			'inline_related_on'   => '1',
			'indexnow_key'        => self::DEFAULT_INDEXNOW_KEY,
		);
		$saved    = get_option( self::OPTION_KEY, array() );
		if ( ! is_array( $saved ) ) {
			$saved = array();
		}
		$merged = wp_parse_args( $saved, $defaults );

		// ca-pub-XXXX biçimini normalize et
		$raw_pub = preg_replace( '/[^0-9]/', '', (string) $merged['adsense_client'] );
		if ( strlen( $raw_pub ) >= 10 ) {
			$merged['adsense_client'] = 'ca-pub-' . $raw_pub;
			$merged['adsense_pub_id'] = 'pub-' . $raw_pub;
		} else {
			$merged['adsense_client'] = self::DEFAULT_ADSENSE_PUB;
			$merged['adsense_pub_id'] = str_replace( 'ca-', '', self::DEFAULT_ADSENSE_PUB );
		}

		return $merged;
	}

	public function ensure_tool_page_and_register_settings() {
		register_setting(
			'habermat_adsense_discover_group',
			self::OPTION_KEY,
			array(
				'sanitize_callback' => array( $this, 'sanitize_settings' ),
			)
		);

		if ( '1' !== get_option( 'habermat_tool_page_v1' ) ) {
			self::on_activate();
			update_option( 'habermat_tool_page_v1', '1', true );
		}
	}

	public function sanitize_settings( $input ) {
		if ( ! is_array( $input ) ) {
			$input = array();
		}
		$raw_digits = preg_replace( '/[^0-9]/', '', isset( $input['adsense_client'] ) ? (string) $input['adsense_client'] : '' );
		$client_id  = strlen( $raw_digits ) >= 10 ? ( 'ca-pub-' . $raw_digits ) : self::DEFAULT_ADSENSE_PUB;

		$clean = array(
			'adsense_enabled'     => ! empty( $input['adsense_enabled'] ) ? '1' : '0',
			'adsense_client'      => $client_id,
			'slot_after_intro'    => preg_replace( '/[^0-9]/', '', isset( $input['slot_after_intro'] ) ? (string) $input['slot_after_intro'] : self::DEFAULT_AD_SLOT ),
			'slot_before_table'   => preg_replace( '/[^0-9]/', '', isset( $input['slot_before_table'] ) ? (string) $input['slot_before_table'] : self::DEFAULT_AD_SLOT ),
			'slot_before_faq'     => preg_replace( '/[^0-9]/', '', isset( $input['slot_before_faq'] ) ? (string) $input['slot_before_faq'] : self::DEFAULT_AD_SLOT ),
			'slot_before_cta'     => preg_replace( '/[^0-9]/', '', isset( $input['slot_before_cta'] ) ? (string) $input['slot_before_cta'] : self::DEFAULT_AD_SLOT ),
			'clean_stacked_ads'   => ! empty( $input['clean_stacked_ads'] ) ? '1' : '0',
			'ads_txt_enabled'     => ! empty( $input['ads_txt_enabled'] ) ? '1' : '0',
			'sticky_next_enabled' => ! empty( $input['sticky_next_enabled'] ) ? '1' : '0',
			'inline_related_on'   => ! empty( $input['inline_related_on'] ) ? '1' : '0',
			'indexnow_key'        => preg_replace( '/[^a-zA-Z0-9_-]/', '', isset( $input['indexnow_key'] ) ? (string) $input['indexnow_key'] : self::DEFAULT_INDEXNOW_KEY ),
		);

		if ( empty( $clean['indexnow_key'] ) ) {
			$clean['indexnow_key'] = self::DEFAULT_INDEXNOW_KEY;
		}

		if ( '1' === $clean['ads_txt_enabled'] ) {
			self::maybe_sync_physical_ads_txt( str_replace( 'ca-', '', $client_id ) );
		}

		// LiteSpeed Cache temizle ki yeni reklam/şema yerleşimi anında yansısın
		do_action( 'litespeed_purge_all' );

		return $clean;
	}

	/**
	 * Fiziksel ads.txt eksikse veya Google yayıncı satırı yoksa güvenli biçimde tamamlar
	 */
	public static function maybe_sync_physical_ads_txt( $pub_id = 'pub-3150747787956246' ) {
		if ( empty( $pub_id ) || 0 !== strpos( $pub_id, 'pub-' ) ) {
			return;
		}
		$ads_file      = ABSPATH . 'ads.txt';
		$required_line = 'google.com, ' . $pub_id . ', DIRECT, f08c47fec0942fa0';

		if ( file_exists( $ads_file ) ) {
			$existing = @file_get_contents( $ads_file );
			if ( false !== $existing && false === strpos( $existing, $pub_id ) && is_writable( $ads_file ) ) {
				$updated = rtrim( $existing ) . "\n" . $required_line . "\n";
				@file_put_contents( $ads_file, $updated );
			}
		} elseif ( is_writable( ABSPATH ) ) {
			@file_put_contents( $ads_file, $required_line . "\n" );
		}
	}

	public function add_plugin_settings_action_link( $links ) {
		$url           = admin_url( 'options-general.php?page=habermat-adsense-kesfet' );
		$settings_link = '<a href="' . esc_url( $url ) . '" style="font-weight:700;color:#ea580c;">AdSense &amp; Keşfet Ayarları</a>';
		array_unshift( $links, $settings_link );
		return $links;
	}

	public function register_admin_settings_menu() {
		add_options_page(
			'Habermat AdSense & Keşfet Hızlandırıcı',
			'Habermat AdSense & Keşfet',
			'manage_options',
			'habermat-adsense-kesfet',
			array( $this, 'render_admin_settings_page' )
		);
	}

	public function render_admin_settings_page() {
		if ( ! current_user_can( 'manage_options' ) ) {
			return;
		}
		$s            = $this->get_settings();
		$ads_file     = ABSPATH . 'ads.txt';
		$ads_txt_body = file_exists( $ads_file ) ? (string) @file_get_contents( $ads_file ) : '';
		$ads_txt_ok   = ( false !== strpos( $ads_txt_body, $s['adsense_pub_id'] ) ) || ( '1' === $s['ads_txt_enabled'] );
		?>
		<div class="wrap">
			<h1>Habermat AdSense Gelir &amp; Google Keşfet Hızlandırıcı (v<?php echo esc_html( self::VERSION ); ?>)</h1>
			<p>Canlı AdSense yerleşimi, CLS koruması, Ad Inserter yığılma temizleyici, Keşfet (Discover) zorunlu meta/şema onarımları ve trafik çarpanı kontrol merkezi.</p>

			<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:14px;margin:18px 0 24px;">
				<div style="background:#fff;border:1px solid #cbd5e1;border-left:5px solid #16a34a;padding:14px 16px;border-radius:8px;">
					<div style="font-size:12px;color:#64748b;font-weight:700;">AKTİF YAYINCI KODU</div>
					<div style="font-size:17px;font-weight:800;color:#0f172a;margin-top:4px;"><?php echo esc_html( $s['adsense_client'] ); ?></div>
				</div>
				<div style="background:#fff;border:1px solid #cbd5e1;border-left:5px solid <?php echo $ads_txt_ok ? '#16a34a' : '#ea580c'; ?>;padding:14px 16px;border-radius:8px;">
					<div style="font-size:12px;color:#64748b;font-weight:700;">ADS.TXT DURUMU</div>
					<div style="font-size:15px;font-weight:700;color:#0f172a;margin-top:4px;">
						<?php echo $ads_txt_ok ? '&#9989; Doğrulandı (DIRECT)' : '&#9888; Kontrol Gerekli'; ?>
						— <a href="<?php echo esc_url( home_url( '/ads.txt' ) ); ?>" target="_blank">Görüntüle</a>
					</div>
				</div>
				<div style="background:#fff;border:1px solid #cbd5e1;border-left:5px solid #2563eb;padding:14px 16px;border-radius:8px;">
					<div style="font-size:12px;color:#64748b;font-weight:700;">KEŞFET &amp; NEWS SITEMAP</div>
					<div style="font-size:15px;font-weight:700;color:#0f172a;margin-top:4px;">
						<a href="<?php echo esc_url( home_url( '/news-sitemap.xml' ) ); ?>" target="_blank">/news-sitemap.xml</a> &bull;
						<a href="<?php echo esc_url( home_url( '/feed/' ) ); ?>" target="_blank">WebSub RSS</a>
					</div>
				</div>
			</div>

			<form method="post" action="options.php" style="background:#fff;padding:22px 26px;border:1px solid #cbd5e1;border-radius:10px;max-width:920px;">
				<?php settings_fields( 'habermat_adsense_discover_group' ); ?>
				<table class="form-table" role="presentation">
					<tr>
						<th scope="row">AdSense Akıllı Yerleşim Motoru</th>
						<td>
							<label>
								<input type="checkbox" name="<?php echo esc_attr( self::OPTION_KEY ); ?>[adsense_enabled]" value="1" <?php checked( $s['adsense_enabled'], '1' ); ?> />
								<strong>CLS korumalı (`min-height: 250px`) yüksek BGBG / CTR yazı içi AdSense yerleşimini etkinleştir</strong>
							</label>
						</td>
					</tr>
					<tr>
						<th scope="row"><label for="hm_ads_client">AdSense Yayıncı Kodu (`ca-pub-...`)</label></th>
						<td>
							<input type="text" id="hm_ads_client" class="regular-text" name="<?php echo esc_attr( self::OPTION_KEY ); ?>[adsense_client]" value="<?php echo esc_attr( $s['adsense_client'] ); ?>" placeholder="ca-pub-3150747787956246" />
							<p class="description">LiteSpeed Cache `data-no-optimize="1"` korumasıyla `&lt;head&gt;` içinde yalnızca 1 kez yüklenir.</p>
						</td>
					</tr>
					<tr>
						<th scope="row">Üst Reklam Yığılmasını Temizle</th>
						<td>
							<label>
								<input type="checkbox" name="<?php echo esc_attr( self::OPTION_KEY ); ?>[clean_stacked_ads]" value="1" <?php checked( $s['clean_stacked_ads'], '1' ); ?> />
								<strong>Ad Inserter vb. eklentilerin ilk 120 kelimeye yığdığı `.code-block` reklam sandviçini ve mükerrer `adsbygoogle.js` yüklemelerini temizle</strong>
							</label>
							<p class="description">Smart Pricing (düşük TBM) cezasını kaldırmak ve reklamları makalenin tamamına dengeli yaymak için açık tutulması önerilir.</p>
						</td>
					</tr>
					<tr>
						<th scope="row"><label for="hm_slot_1">1. Reklam Slot ID (Spot / Özet Sonrası)</label></th>
						<td>
							<input type="text" id="hm_slot_1" class="regular-text" name="<?php echo esc_attr( self::OPTION_KEY ); ?>[slot_after_intro]" value="<?php echo esc_attr( $s['slot_after_intro'] ); ?>" placeholder="9753353044" />
							<p class="description">Above-the-fold en yüksek görüntülenebilirlik (Viewability) ve BGBG alanı. Boş bırakılırsa otomatik reklam/genel slot kullanılır.</p>
						</td>
					</tr>
					<tr>
						<th scope="row"><label for="hm_slot_2">2. Reklam Slot ID (Tablo / 3. Paragraf Öncesi)</label></th>
						<td>
							<input type="text" id="hm_slot_2" class="regular-text" name="<?php echo esc_attr( self::OPTION_KEY ); ?>[slot_before_table]" value="<?php echo esc_attr( $s['slot_before_table'] ); ?>" placeholder="9753353044" />
							<p class="description">Okuyucunun rakam/şart tablosunu incelemek için duraksadığı en yüksek CTR noktası.</p>
						</td>
					</tr>
					<tr>
						<th scope="row"><label for="hm_slot_3">3. Reklam Slot ID (SSS / Son Bölüm Öncesi)</label></th>
						<td>
							<input type="text" id="hm_slot_3" class="regular-text" name="<?php echo esc_attr( self::OPTION_KEY ); ?>[slot_before_faq]" value="<?php echo esc_attr( $s['slot_before_faq'] ); ?>" placeholder="9753353044" />
							<p class="description">Uzun haberlerde (420+ kelime) Sıkça Sorulan Sorular öncesinde gösterilir; kısa yazılarda yoğunluk koruması için otomatik atlanır.</p>
						</td>
					</tr>
					<tr>
						<th scope="row"><label for="hm_slot_4">4. Reklam Slot ID (Başvuru / Hesaplama Kutusu Üstü)</label></th>
						<td>
							<input type="text" id="hm_slot_4" class="regular-text" name="<?php echo esc_attr( self::OPTION_KEY ); ?>[slot_before_cta]" value="<?php echo esc_attr( $s['slot_before_cta'] ); ?>" placeholder="9753353044" />
							<p class="description">Okuyucunun başvuru/hesaplama aksiyonuna geçmeden hemen önceki en yüksek dönüşümlü reklam noktası.</p>
						</td>
					</tr>
					<tr>
						<th scope="row">Otomatik `/ads.txt` Sunucusu</th>
						<td>
							<label>
								<input type="checkbox" name="<?php echo esc_attr( self::OPTION_KEY ); ?>[ads_txt_enabled]" value="1" <?php checked( $s['ads_txt_enabled'], '1' ); ?> />
								<strong>`ads.txt` dosyası silinirse veya eksikse dinamik olarak `google.com, <?php echo esc_html( $s['adsense_pub_id'] ); ?>, DIRECT, f08c47fec0942fa0` sun</strong>
							</label>
						</td>
					</tr>
					<tr>
						<th scope="row">Keşfet Trafik Çarpanı (2-3x Sayfa Görüntüleme)</th>
						<td>
							<label style="display:block;margin-bottom:8px;">
								<input type="checkbox" name="<?php echo esc_attr( self::OPTION_KEY ); ?>[inline_related_on]" value="1" <?php checked( $s['inline_related_on'], '1' ); ?> />
								<strong>Yazı İçi Yüksek CTR "🔥 Sıradaki Önemli Destek &amp; Ödeme Haberi" Kartını Göster</strong>
							</label>
							<label style="display:block;">
								<input type="checkbox" name="<?php echo esc_attr( self::OPTION_KEY ); ?>[sticky_next_enabled]" value="1" <?php checked( $s['sticky_next_enabled'], '1' ); ?> />
								<strong>Mobil Yapışkan "🔥 Sıradaki Önemli Destek Haberi" Alt Okuma Çubuğunu Göster (%28 kaydırma sonrası açılır, 0 CLS)</strong>
							</label>
						</td>
					</tr>
					<tr>
						<th scope="row"><label for="hm_indexnow">IndexNow Doğrulama Anahtarı</label></th>
						<td>
							<input type="text" id="hm_indexnow" class="regular-text" name="<?php echo esc_attr( self::OPTION_KEY ); ?>[indexnow_key]" value="<?php echo esc_attr( $s['indexnow_key'] ); ?>" />
							<p class="description">Doğrulama adresi: <a href="<?php echo esc_url( home_url( '/' . $s['indexnow_key'] . '.txt' ) ); ?>" target="_blank"><?php echo esc_html( home_url( '/' . $s['indexnow_key'] . '.txt' ) ); ?></a></p>
						</td>
					</tr>
				</table>
				<?php submit_button( 'Ayarları Kaydet ve Önbelleği Temizle' ); ?>
			</form>
		</div>
		<?php
	}

	/**
	 * XML güvenli kaçış yardımcısı
	 */
	private function xml_escape( $text ) {
		$text = wp_strip_all_tags( (string) $text );
		$text = html_entity_decode( $text, ENT_QUOTES | ENT_XML1, 'UTF-8' );
		return htmlspecialchars( $text, ENT_XML1 | ENT_QUOTES, 'UTF-8' );
	}

	/**
	 * 1. /news-sitemap.xml, /ads.txt (dinamik yedek) ve /{indexnow_key}.txt İsteklerini Yakala
	 */
	public function handle_virtual_files_and_news_sitemap() {
		if ( empty( $_SERVER['REQUEST_URI'] ) ) {
			return;
		}
		$request_path = parse_url( sanitize_text_field( wp_unslash( $_SERVER['REQUEST_URI'] ) ), PHP_URL_PATH );
		$trimmed_path = rtrim( (string) $request_path, '/' );
		$settings     = $this->get_settings();

		// A) Dinamik /ads.txt (Eğer sunucuda fiziksel ads.txt yoksa WordPress'e düşen isteği anında karşılar)
		if ( '/ads.txt' === $request_path && '1' === $settings['ads_txt_enabled'] ) {
			if ( ! defined( 'DONOTCACHEPAGE' ) ) {
				define( 'DONOTCACHEPAGE', true );
			}
			while ( ob_get_level() > 0 ) {
				ob_end_clean();
			}
			status_header( 200 );
			header( 'Content-Type: text/plain; charset=UTF-8' );
			header( 'Cache-Control: public, max-age=3600' );
			echo 'google.com, ' . esc_html( $settings['adsense_pub_id'] ) . ", DIRECT, f08c47fec0942fa0\n";
			exit;
		}

		// B) Dinamik IndexNow Anahtar Doğrulama Dosyası (/{key}.txt)
		$indexnow_key = $settings['indexnow_key'];
		if ( ! empty( $indexnow_key ) && '/' . $indexnow_key . '.txt' === $request_path ) {
			while ( ob_get_level() > 0 ) {
				ob_end_clean();
			}
			status_header( 200 );
			header( 'Content-Type: text/plain; charset=UTF-8' );
			echo esc_html( $indexnow_key );
			exit;
		}

		// C) Google News Sitemap (/news-sitemap.xml)
		if ( '/news-sitemap.xml' !== $trimmed_path && '/news-sitemap.xml' !== $request_path ) {
			return;
		}

		if ( ! defined( 'DONOTCACHEPAGE' ) ) {
			define( 'DONOTCACHEPAGE', true );
		}
		do_action( 'litespeed_control_set_nocache', 'Habermat Google News Sitemap' );

		while ( ob_get_level() > 0 ) {
			ob_end_clean();
		}

		status_header( 200 );
		header( 'Content-Type: application/xml; charset=UTF-8' );
		header( 'X-Robots-Tag: noindex, follow', true );
		header( 'Cache-Control: no-store, no-cache, must-revalidate, max-age=0' );

		$posts = get_posts(
			array(
				'post_type'              => 'post',
				'post_status'            => 'publish',
				'posts_per_page'         => 200,
				'orderby'                => 'date',
				'order'                  => 'DESC',
				'no_found_rows'          => true,
				'update_post_meta_cache' => false,
				'update_post_term_cache' => false,
				'date_query'             => array(
					array(
						'column' => 'post_date_gmt',
						'after'  => '48 hours ago',
					),
				),
			)
		);

		if ( count( $posts ) < 2 ) {
			$posts = get_posts(
				array(
					'post_type'              => 'post',
					'post_status'            => 'publish',
					'posts_per_page'         => 15,
					'orderby'                => 'date',
					'order'                  => 'DESC',
					'no_found_rows'          => true,
					'update_post_meta_cache' => false,
					'update_post_term_cache' => false,
				)
			);
		}

		echo '<?xml version="1.0" encoding="UTF-8"?>' . "\n";
		echo '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:news="http://www.google.com/schemas/sitemap-news/0.9" xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">' . "\n";

		foreach ( $posts as $p ) {
			$permalink = get_permalink( $p );
			$pub_date  = get_post_time( 'c', true, $p );
			$title     = $this->xml_escape( get_the_title( $p ) );
			if ( empty( $permalink ) || empty( $title ) ) {
				continue;
			}
			$img_info = $this->get_post_discover_image_data( $p->ID );

			echo "\t<url>\n";
			echo "\t\t<loc>" . esc_url( $permalink ) . "</loc>\n";
			echo "\t\t<news:news>\n";
			echo "\t\t\t<news:publication>\n";
			echo "\t\t\t\t<news:name>Haber Mat</news:name>\n";
			echo "\t\t\t\t<news:language>tr</news:language>\n";
			echo "\t\t\t</news:publication>\n";
			echo "\t\t\t<news:publication_date>" . esc_html( $pub_date ) . "</news:publication_date>\n";
			echo "\t\t\t<news:title>" . $title . "</news:title>\n";
			echo "\t\t</news:news>\n";
			if ( ! empty( $img_info['url'] ) ) {
				echo "\t\t<image:image>\n";
				echo "\t\t\t<image:loc>" . esc_url( $img_info['url'] ) . "</image:loc>\n";
				echo "\t\t\t<image:title>" . $title . "</image:title>\n";
				echo "\t\t</image:image>\n";
			}
			echo "\t</url>\n";
		}

		echo "</urlset>\n";
		exit;
	}

	public function append_news_sitemap_to_robots( $output, $public ) {
		if ( '0' === (string) $public ) {
			return $output;
		}
		$news_url = home_url( '/news-sitemap.xml' );
		if ( false === strpos( $output, $news_url ) ) {
			$output .= "\nSitemap: " . esc_url( $news_url ) . "\n";
		}
		return $output;
	}

	/**
	 * 2. <head> içindeki ekstra etiket/kategori/yorum RSS feed bağlantılarını kaldır
	 */
	public function clean_head_feed_bloat() {
		remove_action( 'wp_head', 'feed_links_extra', 3 );
	}

	/**
	 * YALNIZCA yorum, etiket, tekil yazı yorum veya arama feed'lerine noindex bas;
	 * Ana `/feed/` Googlebot-News ve WebSub taraması için açık kalır!
	 */
	public function protect_crawl_budget_headers() {
		if ( is_comment_feed() || ( is_feed() && ( is_tag() || is_category() || is_tax() || is_author() || is_search() || is_singular() ) ) ) {
			header( 'X-Robots-Tag: noindex, follow', true );
		}
	}

	/**
	 * 3. RSS (/feed/) WebSub Hub + 1200x675 <media:content> Kapak Görseli + Anlık Yayın Pingi
	 */
	public function add_rss_media_namespace() {
		echo 'xmlns:media="http://search.yahoo.com/mrss/" ' . "\n";
	}

	public function add_websub_hub_links_to_feed() {
		echo "\t" . '<atom:link rel="hub" href="https://pubsubhubbub.appspot.com/" />' . "\n";
		echo "\t" . '<atom:link rel="hub" href="https://pubsubhubbub.superfeedr.com/" />' . "\n";
	}

	public function add_featured_image_to_rss_item() {
		$post_id = get_the_ID();
		if ( ! $post_id ) {
			return;
		}
		$img = $this->get_post_discover_image_data( $post_id );
		if ( empty( $img['url'] ) ) {
			return;
		}
		$title = $this->xml_escape( ! empty( $img['alt'] ) ? $img['alt'] : get_the_title( $post_id ) );
		echo "\t\t" . '<media:content url="' . esc_url( $img['url'] ) . '" medium="image" width="' . (int) $img['width'] . '" height="' . (int) $img['height'] . '" type="' . esc_attr( $img['mime'] ) . '">' . "\n";
		echo "\t\t\t" . '<media:title type="plain">' . $title . '</media:title>' . "\n";
		echo "\t\t" . '</media:content>' . "\n";
	}

	public function ping_websub_and_indexnow_on_publish( $new_status, $old_status, $post ) {
		if ( ! ( $post instanceof WP_Post ) || 'post' !== $post->post_type || 'publish' !== $new_status ) {
			return;
		}
		// Aynı yazı için 60 saniye içinde mükerrer ping atılmasını önle
		$lock_key = 'hm_ping_lock_' . (int) $post->ID;
		if ( get_transient( $lock_key ) ) {
			return;
		}
		set_transient( $lock_key, 1, 60 );

		$feed_url    = home_url( '/feed/' );
		$sitemap_url = home_url( '/news-sitemap.xml' );
		$post_url    = get_permalink( $post );

		foreach ( array( $feed_url, $sitemap_url ) as $topic_url ) {
			wp_remote_post(
				'https://pubsubhubbub.appspot.com/',
				array(
					'timeout'   => 4,
					'blocking'  => false,
					'sslverify' => true,
					'headers'   => array(
						'Content-Type' => 'application/x-www-form-urlencoded',
					),
					'body'      => array(
						'hub.mode' => 'publish',
						'hub.url'  => $topic_url,
					),
				)
			);
		}

		// IndexNow non-blocking bildirim
		if ( ! empty( $post_url ) ) {
			$settings = $this->get_settings();
			$key      = $settings['indexnow_key'];
			$host     = wp_parse_url( home_url(), PHP_URL_HOST );
			if ( ! empty( $key ) && ! empty( $host ) ) {
				wp_remote_post(
					'https://api.indexnow.org/indexnow',
					array(
						'timeout'   => 4,
						'blocking'  => false,
						'sslverify' => true,
						'headers'   => array(
							'Content-Type' => 'application/json; charset=utf-8',
						),
						'body'      => wp_json_encode(
							array(
								'host'        => $host,
								'key'         => $key,
								'keyLocation' => home_url( '/' . $key . '.txt' ),
								'urlList'     => array( $post_url, $sitemap_url, $feed_url ),
							)
						),
					)
				);
			}
		}
	}

	/**
	 * Yazının kapak görselini Google Keşfet standartlarında (en az 1200x675 tam boy URL + boyut + mime + alt) döndürür
	 */
	private function get_post_discover_image_data( $post_id ) {
		$result = array(
			'url'    => '',
			'width'  => 1200,
			'height' => 675,
			'mime'   => 'image/webp',
			'alt'    => get_the_title( $post_id ),
		);

		$thumb_id = (int) get_post_thumbnail_id( $post_id );
		if ( $thumb_id > 0 ) {
			$full_url = wp_get_attachment_url( $thumb_id );
			$img_src  = wp_get_attachment_image_src( $thumb_id, 'full' );
			if ( is_array( $img_src ) && ! empty( $img_src[0] ) ) {
				$result['url'] = $img_src[0];
				if ( ! empty( $img_src[1] ) && (int) $img_src[1] >= 650 ) {
					$result['width'] = (int) $img_src[1];
				}
				if ( ! empty( $img_src[2] ) && (int) $img_src[2] >= 360 ) {
					$result['height'] = (int) $img_src[2];
				}
			} elseif ( ! empty( $full_url ) ) {
				$result['url'] = $full_url;
			}

			$mime = get_post_mime_type( $thumb_id );
			if ( ! empty( $mime ) ) {
				$result['mime'] = $mime;
			} elseif ( ! empty( $result['url'] ) && false !== stripos( $result['url'], '.jpg' ) ) {
				$result['mime'] = 'image/jpeg';
			}

			$alt = trim( (string) get_post_meta( $thumb_id, '_wp_attachment_image_alt', true ) );
			if ( ! empty( $alt ) ) {
				$result['alt'] = $alt;
			}
		}

		return $result;
	}

	/**
	 * Kurumsal Yayıncı (Publisher) Logosu döndürür
	 */
	private function get_publisher_logo_data() {
		$logo_url = '';
		$width    = 512;
		$height   = 512;

		$custom_logo_id = (int) get_theme_mod( 'custom_logo' );
		if ( $custom_logo_id > 0 ) {
			$src = wp_get_attachment_image_src( $custom_logo_id, 'full' );
			if ( is_array( $src ) && ! empty( $src[0] ) ) {
				$logo_url = $src[0];
				$width    = ! empty( $src[1] ) ? (int) $src[1] : 600;
				$height   = ! empty( $src[2] ) ? (int) $src[2] : 60;
			}
		}
		if ( empty( $logo_url ) ) {
			$site_icon = get_site_icon_url( 512 );
			if ( ! empty( $site_icon ) ) {
				$logo_url = $site_icon;
			}
		}

		return array(
			'url'    => $logo_url,
			'width'  => $width,
			'height' => $height,
		);
	}

	/**
	 * 4. Google Keşfet Zorunlu Meta Garantisi + Tekil LiteSpeed Korumalı AdSense Loader
	 */
	public function enforce_discover_wp_robots( $robots ) {
		if ( is_singular( array( 'post', 'page' ) ) ) {
			if ( empty( $robots['noindex'] ) ) {
				$robots['index']               = true;
				$robots['follow']              = true;
				$robots['max-image-preview']   = 'large';
				$robots['max-snippet']         = '-1';
				$robots['max-video-preview']   = '-1';
			}
		}
		return $robots;
	}

	public function enforce_discover_yoast_robots( $robots_str ) {
		if ( is_singular( array( 'post', 'page' ) ) && false === stripos( (string) $robots_str, 'noindex' ) ) {
			if ( false === stripos( (string) $robots_str, 'max-image-preview:large' ) ) {
				$robots_str = trim( (string) $robots_str, ', ' );
				$robots_str = ( $robots_str ? $robots_str . ', ' : 'index, follow, ' ) . 'max-image-preview:large';
			}
		}
		return $robots_str;
	}

	public function fallback_yoast_social_image( $image_url ) {
		if ( ! empty( $image_url ) || ! is_singular( 'post' ) ) {
			return $image_url;
		}
		$img = $this->get_post_discover_image_data( get_queried_object_id() );
		return ! empty( $img['url'] ) ? $img['url'] : $image_url;
	}

	public function exclude_adsense_from_litespeed( $excludes ) {
		if ( ! is_array( $excludes ) ) {
			$excludes = array();
		}
		$excludes[] = 'adsbygoogle.js';
		$excludes[] = 'googlesyndication.com';
		$excludes[] = 'adsbygoogle';
		return array_values( array_unique( $excludes ) );
	}

	public function start_head_optimizer_buffer() {
		if ( is_admin() || is_feed() || wp_doing_ajax() || ( defined( 'REST_REQUEST' ) && REST_REQUEST ) ) {
			return;
		}
		if ( ob_start() ) {
			$this->head_ob_level = ob_get_level();
		}
	}

	public function finish_head_optimizer_buffer() {
		if ( null === $this->head_ob_level || ob_get_level() !== $this->head_ob_level ) {
			return;
		}
		$head_html           = (string) ob_get_clean();
		$this->head_ob_level = null;

		$settings = $this->get_settings();

		// A) <head> içindeki tüm mükerrer adsbygoogle.js script etiketlerini TEK BİR LiteSpeed korumalı scripte indirge
		if ( '1' === $settings['adsense_enabled'] && ! empty( $settings['adsense_client'] ) ) {
			$head_html = preg_replace(
				'/<script\b[^>]*pagead2\.googlesyndication\.com\/pagead\/js\/adsbygoogle\.js[^>]*>\s*<\/script>\s*/i',
				'',
				$head_html
			);
			$adsense_head_tag = '<script async data-no-optimize="1" data-cfasync="false" src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=' . esc_attr( $settings['adsense_client'] ) . '" crossorigin="anonymous"></script>' . "\n";
			$head_html        = $adsense_head_tag . $head_html;
		}

		// B) Tekil Haber Sayfalarında Eksik Keşfet Meta Etiketlerini (%100 Mükerrersiz) Tamamla
		if ( is_singular( 'post' ) ) {
			$post_id = get_queried_object_id();
			$post    = get_post( $post_id );
			$extra   = '';

			// 1. max-image-preview:large kontrolü
			if ( false === stripos( $head_html, 'max-image-preview:large' ) && false === stripos( $head_html, 'noindex' ) ) {
				if ( preg_match( '/<meta\b[^>]*name=["\']robots["\'][^>]*>/i', $head_html ) ) {
					$head_html = preg_replace(
						'/(<meta\b[^>]*name=["\']robots["\'][^>]*content=["\'])([^"\']*)(["\'][^>]*>)/i',
						'$1$2, max-image-preview:large$3',
						$head_html,
						1
					);
				} else {
					$extra .= '<meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1, max-video-preview:-1" />' . "\n";
				}
			}

			// 2. og:image (1200x675) + twitter:image kontrolü (Yoast WebP yüzünden boş bıraktığında devreye girer)
			$img = $this->get_post_discover_image_data( $post_id );
			if ( ! empty( $img['url'] ) ) {
				if ( false === stripos( $head_html, 'property="og:image"' ) && false === stripos( $head_html, "property='og:image'" ) ) {
					$extra .= '<meta property="og:image" content="' . esc_url( $img['url'] ) . '" />' . "\n";
					$extra .= '<meta property="og:image:secure_url" content="' . esc_url( $img['url'] ) . '" />' . "\n";
					$extra .= '<meta property="og:image:width" content="' . (int) $img['width'] . '" />' . "\n";
					$extra .= '<meta property="og:image:height" content="' . (int) $img['height'] . '" />' . "\n";
					$extra .= '<meta property="og:image:type" content="' . esc_attr( $img['mime'] ) . '" />' . "\n";
					$extra .= '<meta property="og:image:alt" content="' . esc_attr( $img['alt'] ) . '" />' . "\n";
				} else {
					if ( false === stripos( $head_html, 'og:image:width' ) ) {
						$extra .= '<meta property="og:image:width" content="' . (int) $img['width'] . '" />' . "\n";
						$extra .= '<meta property="og:image:height" content="' . (int) $img['height'] . '" />' . "\n";
					}
				}

				if ( false === stripos( $head_html, 'twitter:card' ) ) {
					$extra .= '<meta name="twitter:card" content="summary_large_image" />' . "\n";
				}
				if ( false === stripos( $head_html, 'twitter:image' ) ) {
					$extra .= '<meta name="twitter:image" content="' . esc_url( $img['url'] ) . '" />' . "\n";
				}
			}

			// 3. article:published_time ve article:modified_time garantisi
			if ( $post instanceof WP_Post ) {
				$pub_iso = get_post_time( 'c', true, $post );
				$mod_iso = get_post_modified_time( 'c', true, $post );
				if ( empty( $mod_iso ) ) {
					$mod_iso = $pub_iso;
				}
				if ( false === stripos( $head_html, 'article:published_time' ) && ! empty( $pub_iso ) ) {
					$extra .= '<meta property="article:published_time" content="' . esc_attr( $pub_iso ) . '" />' . "\n";
				}
				if ( false === stripos( $head_html, 'article:modified_time' ) && ! empty( $mod_iso ) ) {
					$extra .= '<meta property="article:modified_time" content="' . esc_attr( $mod_iso ) . '" />' . "\n";
				}
			}

			if ( ! empty( $extra ) ) {
				$head_html .= "\n<!-- Habermat Keşfet Meta Tamamlayıcı v2.0 -->\n" . $extra;
			}
		}

		echo $head_html;
	}

	/**
	 * 6. Yoast JSON-LD @graph Tamiri:
	 * - Dizideki bozuk `false` (boolean) elemanını temizler (Google Rich Results ayrıştırıcı hatasını çözer!)
	 * - Tekil haberlerde `Article` şemasını `NewsArticle` seviyesine yükseltir, eksik `dateModified` ve 1200x675 `image` ekler.
	 */
	public function repair_yoast_schema_graph_for_discover( $graph, $context = null ) {
		if ( ! is_array( $graph ) ) {
			return array();
		}

		// Bozuk boolean `false` veya dizi olmayan düğümleri kesin olarak temizle ve yeniden indeksle
		$clean_graph = array();
		foreach ( $graph as $node ) {
			if ( is_array( $node ) && ! empty( $node ) ) {
				$clean_graph[] = $node;
			}
		}

		if ( ! is_singular( 'post' ) ) {
			return $clean_graph;
		}

		$post_id = get_queried_object_id();
		$post    = get_post( $post_id );
		if ( ! ( $post instanceof WP_Post ) ) {
			return $clean_graph;
		}

		$pub_iso = get_post_time( 'c', true, $post );
		$mod_iso = get_post_modified_time( 'c', true, $post );
		if ( empty( $mod_iso ) ) {
			$mod_iso = $pub_iso;
		}
		$img = $this->get_post_discover_image_data( $post_id );

		foreach ( $clean_graph as $idx => $piece ) {
			$type      = isset( $piece['@type'] ) ? $piece['@type'] : '';
			$type_list = is_array( $type ) ? $type : array( (string) $type );

			if ( array_intersect( $type_list, array( 'Article', 'NewsArticle', 'BlogPosting' ) ) ) {
				$clean_graph[ $idx ]['@type']               = 'NewsArticle';
				$clean_graph[ $idx ]['datePublished']       = $pub_iso;
				$clean_graph[ $idx ]['dateModified']        = $mod_iso;
				$clean_graph[ $idx ]['isAccessibleForFree'] = true;
				$clean_graph[ $idx ]['inLanguage']          = 'tr-TR';

				if ( ! empty( $img['url'] ) ) {
					$clean_graph[ $idx ]['image'] = array(
						array(
							'@type'  => 'ImageObject',
							'url'    => $img['url'],
							'width'  => (int) $img['width'],
							'height' => (int) $img['height'],
						),
						$img['url'],
					);
				}

				$this->yoast_newsarticle_upgraded = true;
			}
		}

		return $clean_graph;
	}

	/**
	 * 7. LCP Kapak Görseli Hızlandırıcı (1024x576 -> 1200x675 `full` + `fetchpriority="high"`)
	 */
	public function upgrade_hero_thumbnail_to_full_1200( $size, $post_id ) {
		if ( ! is_admin() && is_singular( 'post' ) && ! $this->hero_size_upgraded && (int) $post_id === (int) get_queried_object_id() ) {
			$this->hero_size_upgraded = true;
			return 'full';
		}
		return $size;
	}

	public function enhance_lcp_hero_image_attributes( $attr, $attachment, $size ) {
		if ( ! is_admin() && is_singular( 'post' ) && ! $this->hero_attrs_upgraded ) {
			$queried_id = (int) get_queried_object_id();
			$thumb_id   = (int) get_post_thumbnail_id( $queried_id );
			if ( $thumb_id > 0 && isset( $attachment->ID ) && (int) $attachment->ID === $thumb_id ) {
				$this->hero_attrs_upgraded = true;
				$attr['fetchpriority']     = 'high';
				$attr['loading']           = 'eager';
				$attr['decoding']          = 'async';
				if ( empty( $attr['alt'] ) ) {
					$attr['alt'] = get_the_title( $queried_id );
				}
			}
		}
		return $attr;
	}

	/**
	 * Eklenti etkinleştirildiğinde Sorgulama Robotu merkez sayfasını ve ads.txt kaydını oluştur
	 */
	public static function on_activate() {
		self::maybe_sync_physical_ads_txt( str_replace( 'ca-', '', self::DEFAULT_ADSENSE_PUB ) );

		$slug     = 'devlet-ve-belediye-yardimi-sorgulama-robotu';
		$existing = get_page_by_path( $slug, OBJECT, 'page' );
		if ( $existing ) {
			return;
		}

		$page_content = "[habermat_yardim_robotu]\n\n"
			. "<h2>Devlet ve Belediye Yardımı Başvurusu Nasıl Yapılır?</h2>\n"
			. "<p>Sosyal yardımlar hem <strong>Aile ve Sosyal Hizmetler Bakanlığı</strong> (Sosyal Yardımlaşma ve Dayanışma Vakıfları) üzerinden e-Devlet kapısı aracılığıyla hem de ikamet ettiğiniz ilin <strong>Büyükşehir veya İlçe Belediyesi Sosyal Hizmetler Dairesi</strong> üzerinden online başvuru formu ile yapılabilmektedir.</p>\n\n"
			. "<h2>2026 Muhtaçlık Sınırı ve Kişi Başı Gelir Şartı Nedir?</h2>\n"
			. "<p>Bakanlık sosyal yardımlarında temel kriter, hane içinde kişi başına düşen aylık gelirin net asgari ücretin üçte birinden az olmasıdır. Belediye sosyal kart, halk kart, gıda, yakacak ve kırtasiye yardımlarında ise kiracı olma durumu, öğrenci sayısı ve hanedeki yaşlı veya engelli bireyler sosyal inceleme puanlamasında ek öncelik sağlamaktadır.</p>\n\n"
			. "<h2>Sosyal Kart ve Halk Kart Kimlere Verilir?</h2>\n"
			. "<p>Büyükşehir belediyelerinin sunduğu Sosyal Kart ve Halk Kart destekleri; dar gelirli ailelere, asgari ücretle geçinen kiracı hanelere, emeklilere, engelli ve yaşlı vatandaşlara yapılan sosyal inceleme sonrasında tanımlanır ve anlaşmalı yerel marketlerde gıda, hijyen ve temel ihtiyaç alışverişinde kullanılır.</p>";

		wp_insert_post(
			array(
				'post_title'   => '2026 Devlet ve Belediye Yardımı Sorgulama Robotu (Hak Sahipliği Hesaplama)',
				'post_name'    => $slug,
				'post_content' => $page_content,
				'post_status'  => 'publish',
				'post_type'    => 'page',
			)
		);
	}

	/**
	 * CLS Koruma Stilleri + Yedek NewsArticle JSON-LD + Otomatik FAQPage JSON-LD
	 */
	public function output_discover_newsarticle_and_faq_schema() {
		?>
		<style id="habermat-ux-adsense-booster-v2">
			.hm-ymyl-card{margin:28px 0;padding:22px;border-radius:12px;border:1px solid #e2e8f0;background:#f8fafc;color:#1e293b;font-family:inherit;line-height:1.6}
			.dark .hm-ymyl-card,body.dark-mode .hm-ymyl-card,body.kanews-dark .hm-ymyl-card,[data-theme="dark"] .hm-ymyl-card{background:#1e293b;border-color:#334155;color:#f1f5f9}
			.hm-ymyl-badge{display:inline-flex;align-items:center;gap:6px;background:#dcfce7;color:#166534;font-size:12px;font-weight:700;padding:4px 10px;border-radius:999px;margin-bottom:10px}
			.hm-ymyl-title{font-size:18px;font-weight:800;margin:0 0 10px;color:#0f172a}
			.dark .hm-ymyl-title,body.dark-mode .hm-ymyl-title,body.kanews-dark .hm-ymyl-title{color:#fff}
			.hm-ymyl-links{display:flex;flex-wrap:wrap;gap:10px;margin:14px 0}
			.hm-btn{display:inline-flex;align-items:center;gap:6px;padding:10px 15px;border-radius:8px;font-size:14px;font-weight:700;text-decoration:none!important;transition:opacity .2s}
			.hm-btn:hover{opacity:.9}
			.hm-btn-primary{background:#ea580c;color:#fff!important}
			.hm-btn-gov{background:#1d4ed8;color:#fff!important}
			.hm-btn-news{background:#0f766e;color:#fff!important}
			.hm-ymyl-note{font-size:13px;color:#64748b;margin:10px 0 0;border-top:1px solid #e2e8f0;padding-top:10px}
			.dark .hm-ymyl-note,body.dark-mode .hm-ymyl-note,body.kanews-dark .hm-ymyl-note{color:#94a3b8;border-color:#334155}
			/* CLS Korumalı AdSense Konteynerleri */
			.hm-ad-slot{margin:24px auto;padding:8px 0;clear:both;text-align:center;max-width:100%;overflow:hidden}
			.hm-ad-label{display:block;font-size:10px;letter-spacing:.08em;text-transform:uppercase;color:#94a3b8;margin-bottom:4px;line-height:1.2;font-weight:600}
			.hm-ad-reserve{min-height:250px;display:block;width:100%;background:rgba(148,163,184,.04);border-radius:8px}
			@media (max-width:767px){.hm-ad-reserve{min-height:280px}body.single-post{padding-bottom:76px}}
			.kanews-banner{min-height:90px}
			/* Yazı İçi Keşfet İlgili Haber Kartı */
			.hm-inline-related{margin:26px 0;padding:16px 18px;border-radius:12px;background:linear-gradient(135deg,#fff7ed 0%,#ffffff 100%);border:1px solid #fed7aa;border-left:5px solid #ea580c}
			.dark .hm-inline-related,body.dark-mode .hm-inline-related,body.kanews-dark .hm-inline-related,[data-theme="dark"] .hm-inline-related{background:#1e293b;border-color:#475569;border-left-color:#ea580c}
			.hm-ir-header{font-size:12px;font-weight:800;text-transform:uppercase;letter-spacing:.04em;color:#c2410c;margin-bottom:10px;display:flex;align-items:center;gap:6px}
			.dark .hm-ir-header,body.kanews-dark .hm-ir-header{color:#fb923c}
			.hm-ir-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:12px}
			.hm-ir-item{display:flex;align-items:center;gap:12px;text-decoration:none!important;padding:8px;border-radius:8px;background:rgba(255,255,255,.85);border:1px solid #ffedd5;transition:transform .15s}
			.dark .hm-ir-item,body.kanews-dark .hm-ir-item{background:#0f172a;border-color:#334155}
			.hm-ir-item:hover{transform:translateY(-1px)}
			.hm-ir-thumb{width:76px;height:52px;object-fit:cover;border-radius:6px;flex-shrink:0}
			.hm-ir-title{font-size:14px;font-weight:700;line-height:1.35;color:#0f172a;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
			.dark .hm-ir-title,body.kanews-dark .hm-ir-title{color:#f8fafc}
			/* Mobil Yapışkan Sıradaki Haber Çubuğu */
			.hm-sticky-next{position:fixed;left:0;right:0;bottom:0;z-index:9990;background:#0f172a;color:#fff;box-shadow:0 -6px 24px rgba(0,0,0,.28);transform:translateY(110%);transition:transform .28s ease;border-top:2px solid #ea580c}
			.hm-sticky-next.hm-visible{transform:translateY(0)}
			.hm-sn-progress{position:absolute;top:-2px;left:0;height:3px;background:#facc15;width:0%;transition:width .15s linear}
			.hm-sn-inner{max-width:980px;margin:0 auto;padding:9px 14px;display:flex;align-items:center;gap:10px}
			.hm-sn-link{display:flex;align-items:center;gap:10px;flex:1;min-width:0;text-decoration:none!important;color:#fff!important}
			.hm-sn-thumb{width:56px;height:40px;border-radius:6px;object-fit:cover;flex-shrink:0}
			.hm-sn-text{flex:1;min-width:0}
			.hm-sn-kicker{display:block;font-size:11px;font-weight:800;color:#fb923c;line-height:1.2;margin-bottom:2px}
			.hm-sn-title{display:block;font-size:13px;font-weight:700;color:#f8fafc;line-height:1.25;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
			.hm-sn-cta{background:#ea580c;color:#fff;font-size:12px;font-weight:800;padding:7px 11px;border-radius:999px;white-space:nowrap;flex-shrink:0}
			.hm-sn-close{background:transparent;border:1px solid #334155;color:#cbd5e1;width:28px;height:28px;border-radius:50%;font-size:16px;line-height:1;cursor:pointer;flex-shrink:0;display:inline-flex;align-items:center;justify-content:center;padding:0}
		</style>
		<?php
		if ( ! is_singular( array( 'post', 'page' ) ) ) {
			return;
		}
		$post = get_queried_object();
		if ( ! ( $post instanceof WP_Post ) ) {
			return;
		}

		// A) Eğer Yoast aktif değilse veya NewsArticle düğümü üretmediyse tam uyumlu NewsArticle JSON-LD bas
		if ( is_singular( 'post' ) && ! $this->yoast_newsarticle_upgraded ) {
			$pub_iso   = get_post_time( 'c', true, $post );
			$mod_iso   = get_post_modified_time( 'c', true, $post );
			$img       = $this->get_post_discover_image_data( $post->ID );
			$logo_data = $this->get_publisher_logo_data();
			$author_id = (int) $post->post_author;
			$author_nm = get_the_author_meta( 'display_name', $author_id );
			if ( empty( $author_nm ) ) {
				$author_nm = 'Habermat Ekonomi ve Sosyal Destek Masası';
			}

			$publisher_node = array(
				'@type' => 'Organization',
				'name'  => 'Haber Mat',
				'url'   => home_url( '/' ),
			);
			if ( ! empty( $logo_data['url'] ) ) {
				$publisher_node['logo'] = array(
					'@type'  => 'ImageObject',
					'url'    => $logo_data['url'],
					'width'  => (int) $logo_data['width'],
					'height' => (int) $logo_data['height'],
				);
			}

			$news_schema = array(
				'@context'            => 'https://schema.org',
				'@type'               => 'NewsArticle',
				'mainEntityOfPage'    => array(
					'@type' => 'WebPage',
					'@id'   => get_permalink( $post ),
				),
				'headline'            => wp_strip_all_tags( get_the_title( $post ) ),
				'description'         => wp_trim_words( wp_strip_all_tags( has_excerpt( $post ) ? $post->post_excerpt : $post->post_content ), 28 ),
				'datePublished'       => $pub_iso,
				'dateModified'        => ! empty( $mod_iso ) ? $mod_iso : $pub_iso,
				'isAccessibleForFree' => true,
				'inLanguage'          => 'tr-TR',
				'author'              => array(
					'@type' => 'Person',
					'name'  => $author_nm,
					'url'   => home_url( '/kunye/' ),
				),
				'publisher'           => $publisher_node,
			);

			if ( ! empty( $img['url'] ) ) {
				$news_schema['image'] = array(
					array(
						'@type'  => 'ImageObject',
						'url'    => $img['url'],
						'width'  => (int) $img['width'],
						'height' => (int) $img['height'],
					),
					$img['url'],
				);
			}

			echo "\n" . '<script type="application/ld+json" class="habermat-discover-newsarticle-schema">' . wp_json_encode( $news_schema, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES ) . '</script>' . "\n";
		}

		// B) Otomatik FAQPage JSON-LD
		if ( empty( $post->post_content ) || false !== strpos( $post->post_content, 'wp-block-yoast-faq-block' ) ) {
			return;
		}

		$faqs = $this->extract_faqs_from_html( $post->post_content );
		if ( count( $faqs ) < 2 ) {
			return;
		}

		$schema = array(
			'@context'   => 'https://schema.org',
			'@type'      => 'FAQPage',
			'mainEntity' => array(),
		);

		foreach ( $faqs as $item ) {
			$schema['mainEntity'][] = array(
				'@type'          => 'Question',
				'name'           => $item['q'],
				'acceptedAnswer' => array(
					'@type' => 'Answer',
					'text'  => $item['a'],
				),
			);
		}

		echo "\n" . '<script type="application/ld+json" class="habermat-auto-faq-schema">' . wp_json_encode( $schema, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES ) . '</script>' . "\n";
	}

	private function extract_faqs_from_html( $content ) {
		$results = array();
		$pattern = '/<h[23][^>]*>(.*?)<\/h[23]>\s*(<(?:p|ul|ol)[^>]*>.*?<\/(?:p|ul|ol)>)/is';
		if ( ! preg_match_all( $pattern, $content, $matches, PREG_SET_ORDER ) ) {
			return $results;
		}

		$question_keywords = array( '?', 'nedir', 'kimler', 'nasıl', 'ne zaman', 'nereden', 'kaç tl', 'şartları', 'belgeler', 'sorgulama' );

		foreach ( $matches as $m ) {
			$raw_q = trim( wp_strip_all_tags( $m[1] ) );
			$raw_a = trim( preg_replace( '/\s+/', ' ', wp_strip_all_tags( $m[2] ) ) );

			if ( mb_strlen( $raw_q, 'UTF-8' ) < 8 || mb_strlen( $raw_q, 'UTF-8' ) > 160 ) {
				continue;
			}
			if ( mb_strlen( $raw_a, 'UTF-8' ) < 45 ) {
				continue;
			}

			$q_lower     = mb_strtolower( $raw_q, 'UTF-8' );
			$is_question = false;
			foreach ( $question_keywords as $kw ) {
				if ( false !== mb_strpos( $q_lower, $kw, 0, 'UTF-8' ) ) {
					$is_question = true;
					break;
				}
			}
			if ( ! $is_question ) {
				continue;
			}

			if ( '?' !== mb_substr( $raw_q, -1, 1, 'UTF-8' ) ) {
				$raw_q .= '?';
			}
			if ( mb_strlen( $raw_a, 'UTF-8' ) > 500 ) {
				$raw_a = mb_substr( $raw_a, 0, 497, 'UTF-8' ) . '...';
			}

			$results[] = array(
				'q' => $raw_q,
				'a' => $raw_a,
			);

			if ( count( $results ) >= 5 ) {
				break;
			}
		}

		return $results;
	}

	/**
	 * 8. Google İş İlanları (JobPosting Schema) Metabox
	 */
	public function register_job_posting_metabox() {
		add_meta_box(
			'habermat_job_schema_box',
			'Google İş İlanları Kutusu (JobPosting Schema)',
			array( $this, 'render_job_posting_metabox' ),
			'post',
			'normal',
			'high'
		);
	}

	public function render_job_posting_metabox( $post ) {
		wp_nonce_field( 'habermat_save_job_schema', 'habermat_job_schema_nonce' );
		$enabled    = get_post_meta( $post->ID, '_hm_job_enabled', true );
		$org_name   = get_post_meta( $post->ID, '_hm_job_org', true );
		$city       = get_post_meta( $post->ID, '_hm_job_city', true );
		$emp_type   = get_post_meta( $post->ID, '_hm_job_type', true );
		$valid_thru = get_post_meta( $post->ID, '_hm_job_valid_thru', true );
		if ( empty( $emp_type ) ) {
			$emp_type = 'FULL_TIME';
		}
		?>
		<p>
			<label>
				<input type="checkbox" name="hm_job_enabled" value="1" <?php checked( $enabled, '1' ); ?> />
				<strong>Bu haberi Google "İş İlanları" (Google for Jobs) kutusunda göster</strong>
			</label>
		</p>
		<table class="form-table">
			<tr>
				<th><label for="hm_job_org">Alım Yapan Kurum / Belediye</label></th>
				<td><input type="text" id="hm_job_org" name="hm_job_org" value="<?php echo esc_attr( $org_name ); ?>" class="regular-text" placeholder="Örn: Konya Büyükşehir Belediyesi / İŞKUR" /></td>
			</tr>
			<tr>
				<th><label for="hm_job_city">Şehir</label></th>
				<td><input type="text" id="hm_job_city" name="hm_job_city" value="<?php echo esc_attr( $city ); ?>" class="regular-text" placeholder="Örn: Konya / Türkiye Geneli" /></td>
			</tr>
			<tr>
				<th><label for="hm_job_type">Çalışma Şekli</label></th>
				<td>
					<select id="hm_job_type" name="hm_job_type">
						<option value="FULL_TIME" <?php selected( $emp_type, 'FULL_TIME' ); ?>>Tam Zamanlı (FULL_TIME)</option>
						<option value="PART_TIME" <?php selected( $emp_type, 'PART_TIME' ); ?>>Yarı Zamanlı (PART_TIME)</option>
						<option value="TEMPORARY" <?php selected( $emp_type, 'TEMPORARY' ); ?>>Geçici / TYP (TEMPORARY)</option>
						<option value="CONTRACTOR" <?php selected( $emp_type, 'CONTRACTOR' ); ?>>Sözleşmeli (CONTRACTOR)</option>
					</select>
				</td>
			</tr>
			<tr>
				<th><label for="hm_job_valid_thru">Son Başvuru Tarihi</label></th>
				<td><input type="date" id="hm_job_valid_thru" name="hm_job_valid_thru" value="<?php echo esc_attr( $valid_thru ); ?>" /></td>
			</tr>
		</table>
		<?php
	}

	public function save_job_posting_metabox( $post_id ) {
		if ( ! isset( $_POST['habermat_job_schema_nonce'] ) || ! wp_verify_nonce( sanitize_text_field( wp_unslash( $_POST['habermat_job_schema_nonce'] ) ), 'habermat_save_job_schema' ) ) {
			return;
		}
		if ( defined( 'DOING_AUTOSAVE' ) && DOING_AUTOSAVE ) {
			return;
		}
		if ( ! current_user_can( 'edit_post', $post_id ) ) {
			return;
		}

		$enabled = isset( $_POST['hm_job_enabled'] ) ? '1' : '0';
		update_post_meta( $post_id, '_hm_job_enabled', $enabled );

		if ( isset( $_POST['hm_job_org'] ) ) {
			update_post_meta( $post_id, '_hm_job_org', sanitize_text_field( wp_unslash( $_POST['hm_job_org'] ) ) );
		}
		if ( isset( $_POST['hm_job_city'] ) ) {
			update_post_meta( $post_id, '_hm_job_city', sanitize_text_field( wp_unslash( $_POST['hm_job_city'] ) ) );
		}
		if ( isset( $_POST['hm_job_type'] ) ) {
			update_post_meta( $post_id, '_hm_job_type', sanitize_text_field( wp_unslash( $_POST['hm_job_type'] ) ) );
		}
		if ( isset( $_POST['hm_job_valid_thru'] ) ) {
			update_post_meta( $post_id, '_hm_job_valid_thru', sanitize_text_field( wp_unslash( $_POST['hm_job_valid_thru'] ) ) );
		}
	}

	public function output_job_posting_schema() {
		if ( ! is_singular( 'post' ) ) {
			return;
		}
		$post_id = get_queried_object_id();
		if ( '1' !== get_post_meta( $post_id, '_hm_job_enabled', true ) ) {
			return;
		}

		$post       = get_post( $post_id );
		$org_name   = get_post_meta( $post_id, '_hm_job_org', true );
		$city       = get_post_meta( $post_id, '_hm_job_city', true );
		$emp_type   = get_post_meta( $post_id, '_hm_job_type', true );
		$valid_thru = get_post_meta( $post_id, '_hm_job_valid_thru', true );

		if ( empty( $org_name ) ) {
			$org_name = 'Kamu Kurumu / Belediye İlanı';
		}
		if ( empty( $city ) ) {
			$city = 'Türkiye';
		}
		if ( empty( $emp_type ) ) {
			$emp_type = 'FULL_TIME';
		}
		if ( empty( $valid_thru ) ) {
			$valid_thru = gmdate( 'Y-m-d', strtotime( '+30 days', strtotime( $post->post_date_gmt ) ) );
		}

		$schema = array(
			'@context'           => 'https://schema.org/',
			'@type'              => 'JobPosting',
			'title'              => get_the_title( $post_id ),
			'description'        => wp_kses_post( wpautop( wp_trim_words( wp_strip_all_tags( $post->post_content ), 120 ) ) ),
			'datePosted'         => get_post_time( 'c', true, $post ),
			'validThrough'       => $valid_thru . 'T23:59:59+03:00',
			'employmentType'     => $emp_type,
			'hiringOrganization' => array(
				'@type' => 'Organization',
				'name'  => $org_name,
			),
			'jobLocation'        => array(
				'@type'   => 'Place',
				'address' => array(
					'@type'           => 'PostalAddress',
					'addressLocality' => $city,
					'addressCountry'  => 'TR',
				),
			),
		);

		echo "\n" . '<script type="application/ld+json" class="habermat-job-schema">' . wp_json_encode( $schema, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES ) . '</script>' . "\n";
	}

	/**
	 * 9. YMYL E-E-A-T Resmi Başvuru Linkleri + Yardım Sorgulama Robotu Yönlendirme Kartı
	 */
	public function append_ymyl_trust_and_tool_box( $content ) {
		if ( ! is_singular( 'post' ) || ! in_the_loop() || ! is_main_query() ) {
			return $content;
		}

		$post_id  = get_the_ID();
		$title    = mb_strtolower( get_the_title( $post_id ), 'UTF-8' );
		$cats     = wp_get_post_categories( $post_id, array( 'fields' => 'names' ) );
		$cat_str  = mb_strtolower( implode( ' ', (array) $cats ), 'UTF-8' );
		$haystack = $title . ' ' . $cat_str;

		$is_aid_or_job = false;
		$keywords      = array( 'yardım', 'destek', 'belediye', 'sosyal kart', 'personel', 'işkur', 'alım', 'başvuru', 'burs', 'kredi', 'emekli', 'promosyon', 'maaş', 'sgk', 'toki', 'sosyal', 'ödeme' );
		foreach ( $keywords as $kw ) {
			if ( false !== mb_strpos( $haystack, $kw, 0, 'UTF-8' ) ) {
				$is_aid_or_job = true;
				break;
			}
		}

		if ( ! $is_aid_or_job ) {
			return $content;
		}

		$tool_url  = home_url( '/devlet-ve-belediye-yardimi-sorgulama-robotu/' );
		$kunye_url = home_url( '/kunye/' );

		ob_start();
		?>
		<aside class="hm-ymyl-card" aria-label="Resmi Başvuru ve Hak Sahipliği Rehberi">
			<span class="hm-ymyl-badge">&#10003; Doğrulanmış Kamu &amp; Sosyal Destek Rehberi</span>
			<div class="hm-ymyl-title">Hangi Devlet ve Belediye Yardımlarını Alabilirsiniz?</div>
			<p style="margin:0 0 12px;font-size:15px;">
				Hane geliriniz ve kişi sayınıza göre <strong>Sosyal Kart, Nakdi Destek, Gıda/Yakacak Yardımı, Elektrik-Doğalgaz Desteği ve SED</strong> şartlarını sağlayıp sağlamadığınızı ücretsiz hesaplama aracımızla 30 saniyede kontrol edin veya resmi e-Devlet kapısından başvurun:
			</p>
			<div class="hm-ymyl-links">
				<a class="hm-btn hm-btn-primary" href="<?php echo esc_url( $tool_url ); ?>">
					&#128269; 2026 Yardım Hak Sahipliği Sorgulama Robotu
				</a>
				<a class="hm-btn hm-btn-gov" href="https://www.turkiye.gov.tr/aile-ve-sosyal-hizmetler-sosyal-yardim-basvuru-hizmeti" target="_blank" rel="noopener">
					&#127963; e-Devlet Sosyal Yardım Başvuru Ekranı
				</a>
				<a class="hm-btn hm-btn-news" href="https://esube.iskur.gov.tr/Istihdam/AcikIsIlanAra.aspx" target="_blank" rel="noopener">
					&#128188; İŞKUR Güncel İş İlanları
				</a>
			</div>
			<p class="hm-ymyl-note">
				<strong>Editöryal Güvence:</strong> Habermat.com herhangi bir kamu kurumu adına başvuru toplamaz; içerikler resmi kurum duyuruları (<code>.gov.tr</code> ve <code>.bel.tr</code>) kaynak alınarak <a href="<?php echo esc_url( $kunye_url ); ?>">Habermat Editör Masası</a> tarafından bilgilendirme amacıyla hazırlanmıştır.
			</p>
		</aside>
		<?php
		return $content . ob_get_clean();
	}

	/**
	 * Tekil AdSense CLS korumalı responsive reklam birimi HTML'i üretir
	 */
	private function build_adsense_unit_html( $client_id, $slot_id, $pos_slug ) {
		$slot_attr = ! empty( $slot_id ) ? ' data-ad-slot="' . esc_attr( $slot_id ) . '"' : '';
		return "\n"
			. '<div class="hm-ad-slot hm-ad-pos-' . esc_attr( $pos_slug ) . '" data-ad-pos="' . esc_attr( $pos_slug ) . '" aria-label="Sponsorlu Bağlantı">'
			. '<span class="hm-ad-label">REKLAM</span>'
			. '<div class="hm-ad-reserve">'
			. '<ins class="adsbygoogle" style="display:block" data-ad-client="' . esc_attr( $client_id ) . '"' . $slot_attr . ' data-ad-format="auto" data-full-width-responsive="true"></ins>'
			. '</div>'
			. '<script data-no-optimize="1" data-cfasync="false">(adsbygoogle = window.adsbygoogle || []).push({});</script>'
			. '</div>' . "\n";
	}

	/**
	 * Mevcut haberle ilgili yüksek CTR'li 2 sıradaki haberi getirir (hem yazı içi kart hem mobil yapışkan çubuk paylaşır)
	 */
	private function get_next_high_ctr_posts( $current_post_id ) {
		if ( null !== $this->cached_related_posts ) {
			return $this->cached_related_posts;
		}

		$selected = array();
		$seen_ids = array( (int) $current_post_id );

		// Önce aynı kategoriden son haber
		$cat_ids = wp_get_post_categories( $current_post_id, array( 'fields' => 'ids' ) );
		if ( ! empty( $cat_ids ) ) {
			$cat_posts = get_posts(
				array(
					'post_type'              => 'post',
					'post_status'            => 'publish',
					'posts_per_page'         => 2,
					'post__not_in'           => $seen_ids,
					'category__in'           => array_map( 'intval', (array) $cat_ids ),
					'orderby'                => 'date',
					'order'                  => 'DESC',
					'no_found_rows'          => true,
					'update_post_term_cache' => false,
				)
			);
			foreach ( $cat_posts as $cp ) {
				$selected[] = $cp;
				$seen_ids[] = (int) $cp->ID;
				if ( count( $selected ) >= 1 ) {
					break;
				}
			}
		}

		// Son yayınlanan en taze haberlerle 2'ye tamamla
		if ( count( $selected ) < 2 ) {
			$recent_posts = get_posts(
				array(
					'post_type'              => 'post',
					'post_status'            => 'publish',
					'posts_per_page'         => 3,
					'post__not_in'           => $seen_ids,
					'orderby'                => 'date',
					'order'                  => 'DESC',
					'no_found_rows'          => true,
					'update_post_term_cache' => false,
				)
			);
			foreach ( $recent_posts as $rp ) {
				$selected[] = $rp;
				$seen_ids[] = (int) $rp->ID;
				if ( count( $selected ) >= 2 ) {
					break;
				}
			}
		}

		$formatted = array();
		foreach ( $selected as $item ) {
			$thumb_url = get_the_post_thumbnail_url( $item->ID, 'medium' );
			if ( empty( $thumb_url ) ) {
				$thumb_url = get_the_post_thumbnail_url( $item->ID, 'full' );
			}
			$formatted[] = array(
				'id'    => (int) $item->ID,
				'title' => wp_strip_all_tags( get_the_title( $item ) ),
				'url'   => get_permalink( $item ),
				'thumb' => $thumb_url ? $thumb_url : '',
			);
		}

		$this->cached_related_posts = $formatted;
		return $formatted;
	}

	/**
	 * Yazı içi 2'li İlgili Haber Kartı HTML'ini üretir
	 */
	private function build_inline_related_news_html( $post_id ) {
		$items = $this->get_next_high_ctr_posts( $post_id );
		if ( empty( $items ) ) {
			return '';
		}
		$html  = "\n" . '<aside class="hm-inline-related" aria-label="İlgili Önemli Destek Haberleri">';
		$html .= '<div class="hm-ir-header">&#128293; Sıradaki Önemli Destek &amp; Başvuru Haberleri</div>';
		$html .= '<div class="hm-ir-grid">';
		foreach ( $items as $it ) {
			$html .= '<a class="hm-ir-item" href="' . esc_url( $it['url'] ) . '">';
			if ( ! empty( $it['thumb'] ) ) {
				$html .= '<img class="hm-ir-thumb" src="' . esc_url( $it['thumb'] ) . '" alt="' . esc_attr( $it['title'] ) . '" width="76" height="52" loading="lazy" decoding="async" />';
			}
			$html .= '<span class="hm-ir-title">' . esc_html( $it['title'] ) . '</span>';
			$html .= '</a>';
		}
		$html .= '</div></aside>' . "\n";
		return $html;
	}

	/**
	 * Verilen `<div...` başlangıç konumundan itibaren iç içe `<div>...</div>` dengesini sayarak kapanış `</div>` bitiş offsetini döndürür
	 */
	private function find_balanced_div_end( $html, $div_start ) {
		$depth  = 0;
		$offset = (int) $div_start;
		$len    = strlen( $html );
		while ( $offset < $len && preg_match( '/<\/?div\b[^>]*>/i', $html, $m, PREG_OFFSET_CAPTURE, $offset ) ) {
			$tag     = $m[0][0];
			$tag_pos = (int) $m[0][1];
			$after   = $tag_pos + strlen( $tag );
			if ( 0 === stripos( $tag, '</div' ) ) {
				$depth--;
				if ( $depth <= 0 ) {
					return $after;
				}
			} elseif ( substr( rtrim( $tag ), -2 ) !== '/>' ) {
				$depth++;
			}
			$offset = $after;
		}
		return null;
	}

	/**
	 * Eşleşen açılış `<div ...>` etiketine sahip blokları (iç içe div'ler dahil) güvenli şekilde kaldırır
	 */
	private function remove_balanced_divs_by_open_pattern( $html, $open_div_regex, $must_contain = '' ) {
		$search_from = 0;
		$guard       = 0;
		while ( $guard < 25 && preg_match( $open_div_regex, $html, $m, PREG_OFFSET_CAPTURE, $search_from ) ) {
			$guard++;
			$start = (int) $m[0][1];
			$end   = $this->find_balanced_div_end( $html, $start );
			if ( null === $end || $end <= $start ) {
				break;
			}
			$block = substr( $html, $start, $end - $start );
			if ( '' === $must_contain || false !== stripos( $block, $must_contain ) ) {
				$html        = substr( $html, 0, $start ) . substr( $html, $end );
				$search_from = $start;
			} else {
				$search_from = $end;
			}
		}
		return $html;
	}

	/**
	 * 10. Akıllı AdSense Yerleşim, Yığılma Temizleyici & Yazı İçi Keşfet Trafik Çarpanı (Priority 999999)
	 */
	public function distribute_smart_adsense_and_related_cards( $content ) {
		if ( is_admin() || is_feed() || ! is_singular( 'post' ) || ! in_the_loop() || ! is_main_query() ) {
			return $content;
		}
		if ( empty( $content ) || false !== strpos( $content, 'hm-ad-pos-' ) ) {
			return $content;
		}

		$settings = $this->get_settings();
		$post_id  = (int) get_the_ID();

		// A) Kırık tema demo görsel / hatalı loading="true" temizliği
		$content = str_replace( 'loading="true"', 'loading="lazy" decoding="async"', $content );
		$content = preg_replace( '/<img\b[^>]*demo\.kanthemes\.com\.tr[^>]*>/i', '', $content );

		// B) Eski yazılarda hem `.habermat-toc` hem `#toc_container` (`table-of-contents-plus`) varsa mükerrer alt TOC kutusunu kaldır
		if ( false !== strpos( $content, 'habermat-toc' ) && false !== strpos( $content, 'toc_container' ) ) {
			$content = $this->remove_balanced_divs_by_open_pattern( $content, '/<div\b[^>]*\bid=["\']toc_container["\'][^>]*>/i' );
		}

		// C) İlk 120 kelimeye yığılmış Ad Inserter `.code-block` reklam sandviçini ve yazı içi mükerrer `adsbygoogle.js` scriptlerini temizle
		if ( '1' === $settings['clean_stacked_ads'] ) {
			$content = $this->remove_balanced_divs_by_open_pattern(
				$content,
				'/<div\b[^>]*\bclass=["\'][^"\']*\bcode-block\b[^"\']*["\'][^>]*>/i',
				'adsbygoogle'
			);
			$content = preg_replace(
				'/<script\b[^>]*pagead2\.googlesyndication\.com\/pagead\/js\/adsbygoogle\.js[^>]*>\s*<\/script>\s*/i',
				'',
				$content
			);
		}

		$ads_on     = ( '1' === $settings['adsense_enabled'] && ! empty( $settings['adsense_client'] ) );
		$related_on = ( '1' === $settings['inline_related_on'] );
		if ( ! $ads_on && ! $related_on ) {
			return $content;
		}

		$plain_words  = str_word_count( wp_strip_all_tags( $content ), 0, 'ÇĞİÖŞÜçğıöşü0123456789' );
		$client       = $settings['adsense_client'];
		$insertions   = array(); // offset => html
		$ad_positions = array(); // yerleştirilen reklamların metin içi karakter offsetleri (minimum mesafe koruması için)

		$can_place_ad_at = function ( $offset, $min_plain_chars = 520 ) use ( &$ad_positions, $content ) {
			foreach ( $ad_positions as $existing_off ) {
				$start = min( $offset, $existing_off );
				$len   = abs( $offset - $existing_off );
				$slice = wp_strip_all_tags( substr( $content, $start, $len ) );
				if ( mb_strlen( trim( $slice ), 'UTF-8' ) < $min_plain_chars ) {
					return false;
				}
			}
			return true;
		};

		// Yardımcı: Tüm </p> ve <h2> bloklarının konumlarını çıkar
		preg_match_all( '/<\/p>/i', $content, $p_closes, PREG_OFFSET_CAPTURE );
		preg_match_all( '/<h2\b[^>]*>.*?<\/h2>/is', $content, $h2_blocks, PREG_OFFSET_CAPTURE );

		// 1) REKLAM #1: Spot / Özet Kutusundan (`div.habermat-summary-box` iç içe div destekli!) Hemen Sonra (Above-the-fold en yüksek BGBG)
		if ( $ads_on ) {
			$pos_1 = null;
			if ( preg_match( '/<div\b[^>]*class=["\'][^"\']*(?:habermat-summary-box|habermat-summary|habermat-ozet|hm-summary)[^"\']*["\'][^>]*>/i', $content, $sum_open, PREG_OFFSET_CAPTURE ) ) {
				if ( (int) $sum_open[0][1] < 2400 ) {
					$pos_1 = $this->find_balanced_div_end( $content, (int) $sum_open[0][1] );
				}
			}

			// Özet kutusu olmayan eski yazılarda 2. paragraf bitişinden sonra (tek paragrafı reklamla sandviç etmemek için) veya 1. paragraf sonrası
			if ( null === $pos_1 && ! empty( $p_closes[0] ) ) {
				if ( isset( $p_closes[0][1] ) && $p_closes[0][1][1] < 1800 ) {
					$pos_1 = $p_closes[0][1][1] + strlen( $p_closes[0][1][0] );
				} else {
					$pos_1 = $p_closes[0][0][1] + strlen( $p_closes[0][0][0] );
				}
			}

			if ( null !== $pos_1 ) {
				$insertions[ $pos_1 ][] = $this->build_adsense_unit_html( $client, $settings['slot_after_intro'], 'after-intro' );
				$ad_positions[]         = $pos_1;
			}
		}

		// 2) REKLAM #2: Özet Tablosu (.wp-block-table / <table) Hemen Öncesi veya 3./4. Paragraf Sonrası (En yüksek CTR noktası)
		if ( $ads_on ) {
			$pos_2 = null;
			if ( preg_match( '/<figure\b[^>]*wp-block-table[^>]*>|<table\b[^>]*>/i', $content, $tbl_m, PREG_OFFSET_CAPTURE ) ) {
				$cand = (int) $tbl_m[0][1];
				if ( $can_place_ad_at( $cand, 480 ) ) {
					$pos_2 = $cand;
				}
			}
			if ( null === $pos_2 && isset( $h2_blocks[0][1] ) ) {
				$cand = (int) $h2_blocks[0][1][1];
				if ( $can_place_ad_at( $cand, 500 ) ) {
					$pos_2 = $cand;
				}
			}
			if ( null === $pos_2 && ! empty( $p_closes[0] ) ) {
				foreach ( array( 3, 4, 5 ) as $p_idx ) {
					if ( isset( $p_closes[0][ $p_idx ] ) ) {
						$cand = $p_closes[0][ $p_idx ][1] + strlen( $p_closes[0][ $p_idx ][0] );
						if ( $can_place_ad_at( $cand, 500 ) ) {
							$pos_2 = $cand;
							break;
						}
					}
				}
			}
			if ( null !== $pos_2 ) {
				$insertions[ $pos_2 ][] = $this->build_adsense_unit_html( $client, $settings['slot_before_table'], 'before-table' );
				$ad_positions[]         = $pos_2;
			}
		}

		// 3) KEŞFET TRAFİK ÇARPANI: Yazı İçi İlgili Haber Kartı (`habermat-mid-cta` 3. H2'deyse 4. H2 öncesine koy ki iki kart üst üste binmesin!)
		if ( $related_on ) {
			$rel_html = $this->build_inline_related_news_html( $post_id );
			if ( ! empty( $rel_html ) ) {
				$rel_pos     = null;
				$has_mid_cta = ( false !== strpos( $content, 'habermat-mid-cta' ) );
				$target_h2   = ( $has_mid_cta && isset( $h2_blocks[0][3] ) ) ? 3 : 2;
				if ( isset( $h2_blocks[0][ $target_h2 ] ) ) {
					$cand = (int) $h2_blocks[0][ $target_h2 ][1];
					if ( ! isset( $insertions[ $cand ] ) ) {
						$rel_pos = $cand;
					}
				}
				if ( null === $rel_pos && isset( $p_closes[0][6] ) ) {
					$cand = $p_closes[0][6][1] + strlen( $p_closes[0][6][0] );
					if ( ! isset( $insertions[ $cand ] ) ) {
						$rel_pos = $cand;
					}
				}
				if ( null !== $rel_pos ) {
					$insertions[ $rel_pos ][] = $rel_html;
				}
			}
		}

		// 4) REKLAM #4: Başvuru/Hesaplama Kutusu (`div.habermat-action-box` veya `aside.hm-ymyl-card`) Hemen Üstü
		if ( $ads_on ) {
			$pos_4 = null;
			if ( preg_match( '/<div\b[^>]*class=["\'][^"\']*habermat-action-box[^"\']*["\'][^>]*>/i', $content, $act_m, PREG_OFFSET_CAPTURE ) ) {
				$cand = (int) $act_m[0][1];
				if ( $can_place_ad_at( $cand, 480 ) ) {
					$pos_4 = $cand;
				}
			}
			if ( null === $pos_4 && preg_match( '/<aside\b[^>]*hm-ymyl-card[^>]*>/i', $content, $ymyl_m, PREG_OFFSET_CAPTURE ) ) {
				$cand = (int) $ymyl_m[0][1];
				if ( $can_place_ad_at( $cand, 480 ) ) {
					$pos_4 = $cand;
				}
			}
			if ( null === $pos_4 ) {
				$cand = strlen( $content );
				if ( $can_place_ad_at( $cand, 480 ) ) {
					$pos_4 = $cand;
				}
			}
			if ( null !== $pos_4 ) {
				$insertions[ $pos_4 ][] = $this->build_adsense_unit_html( $client, $settings['slot_before_cta'], 'before-cta' );
				$ad_positions[]         = $pos_4;
			}
		}

		// 5) REKLAM #3: Uzun Makalelerde (420+ kelime) SSS (Sıkça Sorulan Sorular) H2 Hemen Öncesi
		if ( $ads_on && $plain_words >= 420 && ! empty( $h2_blocks[0] ) ) {
			$pos_3 = null;
			foreach ( $h2_blocks[0] as $h2_item ) {
				$h2_text = mb_strtolower( wp_strip_all_tags( $h2_item[0] ), 'UTF-8' );
				if ( false !== mb_strpos( $h2_text, 'sıkça sorulan', 0, 'UTF-8' ) || false !== mb_strpos( $h2_text, 'merak edilen', 0, 'UTF-8' ) || false !== mb_strpos( $h2_text, 'sss', 0, 'UTF-8' ) ) {
					$cand = (int) $h2_item[1];
					if ( ! isset( $insertions[ $cand ] ) && $can_place_ad_at( $cand, 520 ) ) {
						$pos_3 = $cand;
						break;
					}
				}
			}
			if ( null !== $pos_3 ) {
				$insertions[ $pos_3 ][] = $this->build_adsense_unit_html( $client, $settings['slot_before_faq'], 'before-faq' );
				$ad_positions[]         = $pos_3;
			}
		}

		if ( empty( $insertions ) ) {
			return $content;
		}

		// Sondan başa doğru (azalan offset) ekle ki hiçbir offset kaymasın ve HTML yapısı %100 korunsun
		krsort( $insertions, SORT_NUMERIC );
		foreach ( $insertions as $offset => $chunks ) {
			$combined_chunk = implode( '', $chunks );
			$content        = substr( $content, 0, (int) $offset ) . $combined_chunk . substr( $content, (int) $offset );
		}

		return $content;
	}

	/**
	 * 11. Keşfet Trafik Çarpanı: Mobil Yapışkan "🔥 Sıradaki Önemli Destek Haberi" Alt Okuma Çubuğu
	 */
	public function output_sticky_next_article_bar() {
		if ( is_admin() || ! is_singular( 'post' ) ) {
			return;
		}
		$settings = $this->get_settings();
		if ( '1' !== $settings['sticky_next_enabled'] ) {
			return;
		}
		$items = $this->get_next_high_ctr_posts( get_queried_object_id() );
		if ( empty( $items[0] ) ) {
			return;
		}
		$next = $items[0];
		?>
		<div id="hm-sticky-next-bar" class="hm-sticky-next" role="complementary" aria-label="Sıradaki Önemli Destek Haberi">
			<div id="hm-sn-prog" class="hm-sn-progress"></div>
			<div class="hm-sn-inner">
				<a class="hm-sn-link" href="<?php echo esc_url( $next['url'] ); ?>">
					<?php if ( ! empty( $next['thumb'] ) ) : ?>
						<img class="hm-sn-thumb" src="<?php echo esc_url( $next['thumb'] ); ?>" alt="<?php echo esc_attr( $next['title'] ); ?>" width="56" height="40" loading="lazy" decoding="async" />
					<?php endif; ?>
					<span class="hm-sn-text">
						<span class="hm-sn-kicker">&#128293; SIRADAKİ ÖNEMLİ DESTEK HABERİ</span>
						<span class="hm-sn-title"><?php echo esc_html( $next['title'] ); ?></span>
					</span>
					<span class="hm-sn-cta">Oku &rarr;</span>
				</a>
				<button type="button" id="hm-sn-close" class="hm-sn-close" aria-label="Kapat">&times;</button>
			</div>
		</div>
		<script data-no-optimize="1">
		(function(){
			var bar = document.getElementById('hm-sticky-next-bar');
			var prog = document.getElementById('hm-sn-prog');
			var closeBtn = document.getElementById('hm-sn-close');
			if(!bar) return;
			var dismissed = false;
			if(closeBtn){
				closeBtn.addEventListener('click', function(){
					dismissed = true;
					bar.classList.remove('hm-visible');
				});
			}
			var ticking = false;
			window.addEventListener('scroll', function(){
				if(dismissed || ticking) return;
				ticking = true;
				window.requestAnimationFrame(function(){
					var doc = document.documentElement;
					var scrollTop = window.pageYOffset || doc.scrollTop || 0;
					var maxScroll = Math.max((doc.scrollHeight || 1) - window.innerHeight, 1);
					var ratio = Math.min(Math.max(scrollTop / maxScroll, 0), 1);
					if(prog) prog.style.width = Math.round(ratio * 100) + '%';
					if(ratio >= 0.25 && scrollTop > 260){
						bar.classList.add('hm-visible');
					} else {
						bar.classList.remove('hm-visible');
					}
					ticking = false;
				});
			}, {passive: true});
		})();
		</script>
		<?php
	}

	/**
	 * 12. [habermat_yardim_robotu] İnteraktif Sorgulama Aracı Shortcode
	 */
	public function render_aid_calculator_shortcode() {
		$city_links = array(
			'İzmir'      => home_url( '/category/izmir-belediye-yardimlari/' ),
			'Ankara'     => home_url( '/category/ankara-belediye-yardimlari/' ),
			'İstanbul'   => home_url( '/category/istanbul-belediye-yardimlari/' ),
			'Bursa'      => home_url( '/category/bursa-belediye-yardimlari/' ),
			'Antalya'    => home_url( '/category/antalya-belediye-yardimlari/' ),
			'Adana'      => home_url( '/category/adana-belediye-yardimlari/' ),
			'Konya'      => home_url( '/category/konya-belediye-yardimlari/' ),
			'Gaziantep'  => home_url( '/gaziantep-buyuksehir-belediyesi-yardim-basvurusu/' ),
			'Mersin'     => home_url( '/category/mersin-belediye-yardimlari/' ),
			'Kayseri'    => home_url( '/kayseri-buyuksehir-belediyesi-yardim-basvurusu/' ),
			'Denizli'    => home_url( '/denizli-buyuksehir-belediyesi-yardim-basvurusu/' ),
			'Hatay'      => home_url( '/hatay-buyuksehir-belediyesi-yardim-basvurusu/' ),
			'Manisa'     => home_url( '/manisa-buyuksehir-belediyesi-yardim-basvurusu/' ),
			'Tekirdağ'   => home_url( '/tekirdag-buyuksehir-belediyesi-yardim-basvurusu/' ),
			'Şanlıurfa'  => home_url( '/category/sanliurfa-belediye-yardimlari/' ),
		);

		ob_start();
		?>
		<div id="hm-calc-wrap" style="max-width:780px;margin:20px auto;padding:26px;border-radius:16px;background:#ffffff;border:2px solid #ea580c;box-shadow:0 10px 30px rgba(0,0,0,0.06);color:#0f172a;font-family:inherit;">
			<div style="display:inline-block;background:#ffedd5;color:#9a3412;font-weight:700;font-size:13px;padding:5px 12px;border-radius:999px;margin-bottom:10px;">
				2026 Güncel Sosyal Yardım Kriterleri
			</div>
			<h2 style="margin:0 0 8px;font-size:24px;line-height:1.3;color:#0f172a;">Devlet ve Belediye Yardımı Hak Sahipliği Sorgulama Robotu</h2>
			<p style="margin:0 0 20px;color:#475569;font-size:15px;">
				Hane gelirinizi, kişi sayısını ve durumunuzu seçin; başvurabileceğiniz tüm <strong>Bakanlık ve Büyükşehir Belediyesi</strong> desteklerini anında listeleyin. *(Kişisel veri kaydedilmez, hesaplama tarayıcınızda yapılır.)*
			</p>

			<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:16px;margin-bottom:18px;">
				<div>
					<label for="hm_income" style="display:block;font-weight:700;font-size:14px;margin-bottom:6px;">Hane Aylık Toplam Geliri (TL)</label>
					<input type="number" id="hm_income" min="0" step="500" value="22000" style="width:100%;padding:11px 12px;border:1px solid #cbd5e1;border-radius:8px;font-size:16px;box-sizing:border-box;" />
				</div>
				<div>
					<label for="hm_people" style="display:block;font-weight:700;font-size:14px;margin-bottom:6px;">Hanede Yaşayan Kişi Sayısı</label>
					<select id="hm_people" style="width:100%;padding:11px 12px;border:1px solid #cbd5e1;border-radius:8px;font-size:16px;box-sizing:border-box;">
						<option value="1">1 Kişi</option>
						<option value="2">2 Kişi</option>
						<option value="3">3 Kişi</option>
						<option value="4" selected>4 Kişi</option>
						<option value="5">5 Kişi</option>
						<option value="6">6 Kişi</option>
						<option value="7">7+ Kişi</option>
					</select>
				</div>
				<div>
					<label for="hm_housing" style="display:block;font-weight:700;font-size:14px;margin-bottom:6px;">Konut Durumu</label>
					<select id="hm_housing" style="width:100%;padding:11px 12px;border:1px solid #cbd5e1;border-radius:8px;font-size:16px;box-sizing:border-box;">
						<option value="kiraci" selected>Kiracı</option>
						<option value="evsahibi">Ev Sahibi (Tek Konut)</option>
						<option value="akraba">Akraba Yanında / Kira Ödemiyor</option>
					</select>
				</div>
				<div>
					<label for="hm_city" style="display:block;font-weight:700;font-size:14px;margin-bottom:6px;">Yaşadığınız İl</label>
					<select id="hm_city" style="width:100%;padding:11px 12px;border:1px solid #cbd5e1;border-radius:8px;font-size:16px;box-sizing:border-box;">
						<option value="Genel">İl Seçiniz (Tüm Türkiye)</option>
						<?php foreach ( $city_links as $city_name => $c_url ) : ?>
							<option value="<?php echo esc_attr( $city_name ); ?>" data-url="<?php echo esc_url( $c_url ); ?>"><?php echo esc_html( $city_name ); ?></option>
						<?php endforeach; ?>
						<option value="Diğer">Diğer İller</option>
					</select>
				</div>
			</div>

			<div style="margin-bottom:18px;padding:14px;background:#f8fafc;border-radius:10px;border:1px solid #e2e8f0;">
				<div style="font-weight:700;font-size:14px;margin-bottom:8px;">Hanedeki Özel Durumlar (Varsa İşaretleyin):</div>
				<div style="display:flex;flex-wrap:wrap;gap:14px;font-size:14px;">
					<label style="cursor:pointer;"><input type="checkbox" id="hm_child" checked /> İlkokul/Ortaokul/Lise öğrencisi var</label>
					<label style="cursor:pointer;"><input type="checkbox" id="hm_baby" /> 0-6 yaş bebek/çocuk var</label>
					<label style="cursor:pointer;"><input type="checkbox" id="hm_elder" /> 65 yaş üstü birey var</label>
					<label style="cursor:pointer;"><input type="checkbox" id="hm_disabled" /> %40+ engelli birey var</label>
					<label style="cursor:pointer;"><input type="checkbox" id="hm_jobless" /> İşsiz birey var (18-55 yaş)</label>
				</div>
			</div>

			<button type="button" id="hm_calc_btn" style="width:100%;padding:14px 20px;background:#ea580c;color:#fff;border:none;border-radius:10px;font-size:17px;font-weight:800;cursor:pointer;">
				Başvurabileceğim Yardımları Hesapla
			</button>

			<div id="hm_calc_result" style="display:none;margin-top:22px;padding-top:20px;border-top:2px dashed #cbd5e1;"></div>
		</div>

		<script>
		(function(){
			var btn = document.getElementById('hm_calc_btn');
			if(!btn) return;
			btn.addEventListener('click', function(){
				var income = parseFloat(document.getElementById('hm_income').value) || 0;
				var people = parseInt(document.getElementById('hm_people').value, 10) || 1;
				var housing = document.getElementById('hm_housing').value;
				var citySel = document.getElementById('hm_city');
				var city = citySel.value;
				var cityUrl = citySel.options[citySel.selectedIndex].getAttribute('data-url') || '';
				var hasChild = document.getElementById('hm_child').checked;
				var hasBaby = document.getElementById('hm_baby').checked;
				var hasElder = document.getElementById('hm_elder').checked;
				var hasDisabled = document.getElementById('hm_disabled').checked;
				var hasJobless = document.getElementById('hm_jobless').checked;

				var perCapita = Math.round(income / people);
				var sydvThreshold = 9358;
				var muniThreshold = 13500;

				var list = [];
				if (perCapita <= sydvThreshold) {
					list.push({
						title: 'SYDV Nakdi Yardım, Gıda ve Kömür/Yakacak Desteği',
						org: 'Aile ve Sosyal Hizmetler Bakanlığı (e-Devlet)',
						desc: 'Kişi başı geliriniz (' + perCapita.toLocaleString('tr-TR') + ' TL) muhtaçlık sınırının altında olduğu için Sosyal Yardımlaşma Vakfı temel desteklerine uygunsunuz.'
					});
					list.push({
						title: 'Elektrik ve Doğalgaz Tüketim Desteği (Fatura Yardımı)',
						org: 'PTT / e-Devlet Sosyal Yardım',
						desc: 'Hane büyüklüğüne göre aylık elektrik faturası indirimi ve kış dönemi doğalgaz destek ödemesi alabilirsiniz.'
					});
				}
				if (perCapita <= muniThreshold) {
					list.push({
						title: (city !== 'Genel' && city !== 'Diğer' ? city + ' ' : '') + 'Büyükşehir Belediyesi Sosyal Kart / Halk Kart ve Market Desteği',
						org: 'Belediye Sosyal Hizmetler Dairesi',
						desc: (housing === 'kiraci' ? 'Kiracı olmanız belediye sosyal incelemesinde öncelik sağlar. ' : '') + 'Gıda kartı, su faturası indirimi ve sosyal market desteğine başvurabilirsiniz.'
					});
				}
				if (hasChild && perCapita <= muniThreshold) {
					list.push({
						title: 'Kırtasiye, Okul Servisi / Ulaşım Kartı ve Eğitim Desteği (SED / Şartlı Eğitim)',
						org: 'Bakanlık & Belediye Eğitim Yardımları',
						desc: 'Öğrencisi bulunan dar gelirli hanelere düzenli Şartlı Eğitim Yardımı, belediye kırtasiye ödemesi ve indirimli/ücretsiz öğrenci ulaşım desteği verilir.'
					});
				}
				if (hasBaby && perCapita <= muniThreshold) {
					list.push({
						title: 'Süt Yardımı, Bebek Paketi ve Şartlı Sağlık Desteği',
						org: 'Belediye & Aile Bakanlığı',
						desc: '0-6 yaş çocuklu aileler için belediye süt/mama desteği ve Bakanlık Şartlı Sağlık ödemesi mevcuttur.'
					});
				}
				if (hasElder && perCapita <= sydvThreshold) {
					list.push({
						title: '65 Yaş Yaşlılık Aylığı ve Evde Bakım / Sıcak Yemek Hizmeti',
						org: 'SYDV & Belediye Yaşlı Destek Merkezi',
						desc: 'Sosyal güvencesi olmayan 65 yaş üstü bireyler düzenli yaşlı aylığı ve belediye evde bakım hizmetinden yararlanabilir.'
					});
				}
				if (hasDisabled && perCapita <= (sydvThreshold * 2)) {
					list.push({
						title: 'Engelli Aylığı, Evde Bakım Maaşı ve Ücretsiz Ulaşım Kartı',
						org: 'Aile Bakanlığı & Büyükşehir Belediyesi',
						desc: '%40 ve üzeri engelli raporu olan bireyler engelli aylığı, ağır engelli ibaresi varsa Evde Bakım Maaşı alabilir.'
					});
				}
				if (hasJobless) {
					list.push({
						title: 'İŞKUR İşgücü Uyum Programı (İÜP / TYP) ve Belediye Personel Alımları',
						org: 'İŞKUR e-Şube & Kamu İlanları',
						desc: 'KPSS şartı aranmayan belediye şirket alımları ve İŞKUR dönemsel kamu çalışma programlarına hemen başvurabilirsiniz.'
					});
				}

				var html = '<div style="padding:14px 16px;border-radius:10px;background:#fff7ed;border:1px solid #fed7aa;margin-bottom:16px;">';
				html += '<strong>Hesaplanan Kişi Başı Aylık Gelir:</strong> <span style="font-size:19px;color:#c2410c;font-weight:800;">' + perCapita.toLocaleString('tr-TR') + ' TL</span> ';
				html += '(' + people + ' kişilik hane)';
				html += '</div>';

				if (list.length === 0) {
					html += '<p style="font-size:15px;">Kişi başı geliriniz temel muhtaçlık sınırının üzerinde görünüyor; ancak <strong>belediye bursları, gençlik kartları, faizsiz evlilik/esnaf kredileri ve KPSS\'li/KPSS\'siz kamu personel alımlarına</strong> başvurabilirsiniz.</p>';
				} else {
					html += '<h3 style="margin:0 0 12px;font-size:18px;color:#15803d;">&#9989; Başvurabileceğiniz ' + list.length + ' Destek Programı Bulundu:</h3>';
					for (var i = 0; i < list.length; i++) {
						html += '<div style="padding:14px;margin-bottom:10px;border-radius:10px;border:1px solid #cbd5e1;background:#f8fafc;">';
						html += '<div style="font-weight:800;font-size:16px;color:#0f172a;">' + (i+1) + '. ' + list[i].title + '</div>';
						html += '<div style="font-size:12px;font-weight:700;color:#1d4ed8;margin:3px 0 6px;">Kurum: ' + list[i].org + '</div>';
						html += '<div style="font-size:14px;color:#334155;">' + list[i].desc + '</div>';
						html += '</div>';
					}
				}

				html += '<div style="margin-top:16px;display:flex;flex-wrap:wrap;gap:10px;">';
				if (cityUrl) {
					html += '<a href="' + cityUrl + '" style="padding:11px 16px;background:#ea580c;color:#fff;border-radius:8px;text-decoration:none;font-weight:700;font-size:14px;">&#128073; ' + city + ' Belediyesi Güncel Başvuru Rehberini Aç</a>';
				}
				html += '<a href="https://www.turkiye.gov.tr/aile-ve-sosyal-hizmetler-sosyal-yardim-basvuru-hizmeti" target="_blank" rel="noopener" style="padding:11px 16px;background:#1d4ed8;color:#fff;border-radius:8px;text-decoration:none;font-weight:700;font-size:14px;">e-Devlet Başvuru Ekranına Git</a>';
				html += '</div>';

				var box = document.getElementById('hm_calc_result');
				box.innerHTML = html;
				box.style.display = 'block';
			});
		})();
		</script>
		<?php
		return ob_get_clean();
	}
}

register_activation_hook( __FILE__, array( 'Habermat_Buyume_Paketi', 'on_activate' ) );
new Habermat_Buyume_Paketi();
