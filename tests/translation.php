<?php
// Unit-level option scoping tests; browser integration is recorded separately.
require_once __DIR__ . '/php-unit.php';
function remove_filter( $hook, $callback, $priority = 10 ) {
    global $captured_filters;
    foreach ( $captured_filters as $key => $row ) if ( $row[0] === $hook && $row[1] === $callback && ( $row[2] ?? 10 ) === $priority ) unset( $captured_filters[ $key ] );
    return true;
}
function do_shortcode( $shortcode ) {
    global $options, $captured_filters, $translation_provider, $translation_shortcode, $translation_throw;
    $translation_shortcode = $shortcode;
    $translation_provider = $options['GTranslate'];
    foreach ( $captured_filters as $row ) if ( $row[0] === 'option_GTranslate' ) $translation_provider = call_user_func( $row[1], $translation_provider );
    if ( ! empty( $translation_throw ) ) throw new Exception( 'Simulated provider failure' );
    return '<select class="gt_selector"></select>';
}
verify( 'Fallback catalog permits configuring before GTranslate activation', count( GRID_Accessibility_Toolbar::translation_catalog() ) >= 104 );
if ( ! class_exists( 'GTranslate' ) ) {
    class GTranslate { public static $lang_array = array( 'en' => 'English', 'de' => 'German', 'fr' => 'French', 'zh-CN' => 'Chinese (Simplified)' ); }
}
verify( 'Installed provider catalog determines supported languages', count( GRID_Accessibility_Toolbar::translation_catalog() ) === 4 );
$base = GRID_Accessibility_Toolbar::defaults();
verify( 'Existing installations inherit the main language list by default', $base['translation_language_mode'] === 'inherit' );
$bad = GRID_Accessibility_Toolbar::sanitize( array( 'translation_language_mode' => array( 'all' ), 'translation_languages' => 'fr' ) );
verify( 'Malformed language settings are rejected safely', $bad['translation_language_mode'] === 'inherit' && $bad['translation_languages'] === array() );
$custom = GRID_Accessibility_Toolbar::sanitize( array( 'translation_language_mode' => 'custom', 'translation_languages' => array( 'fr', 'fr', 'zh-CN', 'javascript:bad', array( 'en' ), 'xx' ) ) );
verify( 'Custom languages reject unsupported codes and malformed values', count( $custom['translation_languages'] ) === 2 && in_array( 'fr', $custom['translation_languages'], true ) && in_array( 'zh-CN', $custom['translation_languages'], true ) );
$options['GTranslate'] = array( 'default_language' => 'en', 'incl_langs' => array( 'en', 'de' ), 'fincl_langs' => array( 'en', 'de' ), 'pro_version' => false, 'detect_browser_language' => false, 'custom_css' => 'original', 'wrapper_selector' => '.header-languages' );
$original = $options['GTranslate']; $hash = serialize( $options );
$captured_filters = array(); $translation_throw = false;
$markup = GRID_Accessibility_Toolbar::translation_selector( $base );
verify( 'Inherited selector uses the unchanged main configuration', $translation_provider === $original && count( $captured_filters ) === 0 );
verify( 'Embedded selector has an isolated inline wrapper', strpos( $translation_shortcode, 'position="inline"' ) !== false && strpos( $translation_shortcode, '#grid-a11y-translation .grid-a11y-gtranslate' ) !== false && strpos( $markup, '<div class="grid-a11y-gtranslate"></div>' ) === 0 );
$all = array_merge( $base, array( 'translation_language_mode' => 'all' ) );
GRID_Accessibility_Toolbar::translation_selector( $all );
verify( 'All languages expands only the embedded instance', count( $translation_provider['incl_langs'] ) === 4 && in_array( 'fr', $translation_provider['incl_langs'], true ) );
verify( 'Language override preserves source, account and other provider settings', $translation_provider['default_language'] === 'en' && $translation_provider['pro_version'] === false && $translation_provider['detect_browser_language'] === false && $translation_provider['custom_css'] === 'original' );
verify( 'Original option data and option filters are unchanged after rendering', serialize( $options ) === $hash && count( $captured_filters ) === 0 );
GRID_Accessibility_Toolbar::translation_selector( $custom );
verify( 'Custom languages always include the original for reset', $translation_provider['incl_langs'][0] === 'en' && count( $translation_provider['incl_langs'] ) === 3 && ! in_array( 'de', $translation_provider['incl_langs'], true ) );
$empty = array_merge( $base, array( 'translation_language_mode' => 'custom' ) );
GRID_Accessibility_Toolbar::translation_selector( $empty );
verify( 'Empty custom selection exposes only the original language', $translation_provider['incl_langs'] === array( 'en' ) );
$translation_throw = true; $threw = false;
try { GRID_Accessibility_Toolbar::translation_selector( $all ); } catch ( Exception $error ) { $threw = true; }
verify( 'Provider failure still restores the global filter state', $threw && count( $captured_filters ) === 0 && serialize( $options ) === $hash );
echo 'TRANSLATION CHECKS COMPLETE ' . $count . "\n";
