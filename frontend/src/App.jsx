
import { Routes, Route } from 'react-router-dom';

import Home from './pages/Home';
import PrivacyPolicy from './pages/PrivacyPolicy';
import About from './pages/About';
import Contact from './pages/Contact';
import NotFound from './pages/NotFound';

import Guides from './pages/guides/Guides';
import TechnicalSeoChecklist from './pages/guides/TechnicalSeoChecklist';
import MetaTagsGuide from './pages/guides/MetaTagsGuide';
import PageSpeedGuide from './pages/guides/PageSpeedGuide';

import './styles/App.css';
function App() {
    return (
        <Routes>
            <Route path="/" element={<Home />} />
            <Route path="/about" element={<About />} />
            <Route path="/contact" element={<Contact />} />
            <Route path="/privacy-policy" element={<PrivacyPolicy />} />
            <Route path="/guides" element={<Guides />} />

            <Route
                path="/guides/technical-seo-checklist"
                element={<TechnicalSeoChecklist />}
            />
            <Route
                path="/guides/meta-tags-guide"
                element={<MetaTagsGuide />}
            />
            <Route
                path="/guides/page-speed-guide"
                element={<PageSpeedGuide />}
            />

            <Route path="*" element={<NotFound />} />
        </Routes>
    );
}

export default App;
