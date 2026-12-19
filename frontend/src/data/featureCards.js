import {
    IconTag,
    IconFileText,
    IconShield,
    IconZap,
    IconSearch,
    IconDownload,
} from '../components/icons';

const FEATURE_CARDS = [
    { Icon: IconTag, label: 'Meta & Social', desc: 'Title, description, canonical, Open Graph, Twitter Card' },
    { Icon: IconFileText, label: 'Content', desc: 'H1/H2/H3 structure, word count, image alt text' },
    { Icon: IconShield, label: 'Technical', desc: 'HTTPS, viewport, favicon, language, structured data' },
    { Icon: IconZap, label: 'Performance', desc: 'Page load speed vs 2-second benchmark' },
    { Icon: IconSearch, label: 'Crawlability', desc: 'robots.txt, sitemap.xml, broken links' },
    { Icon: IconDownload, label: 'PDF Report', desc: 'Download a full audit report for any URL' },
];

export default FEATURE_CARDS;