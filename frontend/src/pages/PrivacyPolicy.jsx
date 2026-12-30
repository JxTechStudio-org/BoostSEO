
import React from 'react';
import { Link } from 'react-router-dom';

const PrivacyPolicy = () => {
    return (
        <div className="relative min-h-screen w-full flex flex-col items-center overflow-x-hidden bg-[#020617] py-20 px-4">
            <div className="stars"></div>
            <div className="twinkling"></div>

            <div className="relative z-10 w-full max-w-4xl bg-white/5 backdrop-blur-xl p-8 md:p-12 rounded-3xl border border-white/10 shadow-2xl">
                <Link to="/" className="text-blue-400 hover:text-blue-300 mb-8 inline-block transition-colors font-medium">
                    ← Back to BoostSEO
                </Link>

                <h1 className="text-4xl font-extrabold mb-2 text-transparent bg-clip-text bg-gradient-to-r from-blue-400 to-purple-500">
                    Privacy Policy
                </h1>
                <p className="text-gray-400 mb-8 text-sm">Last updated: December 20, 2026</p>

                <div className="space-y-8 text-gray-300 leading-relaxed">

                    <section>
                        <h2 className="text-xl font-bold text-white mb-3">1. Introduction</h2>
                        <p>
                            Welcome to <strong className="text-white">BoostSEO</strong> ("we", "our", or "us").
                            BoostSEO is a free SEO audit tool operated by JX Tech Studio.
                            This Privacy Policy explains how we collect, use, store, and share information
                            when you use our website at boostseo.app (the "Service").
                            The Service is intended for individuals aged 18 and over.
                        </p>
                    </section>

                    <section>
                        <h2 className="text-xl font-bold text-white mb-3">2. Contact and Data Protection</h2>
                        <p>
                            For questions about this Privacy Policy or to exercise your data protection rights,
                            you can contact our Data Protection Officer at:
                        </p>
                        <p className="mt-3">
                            <a href="mailto:info@jxtechstudio.com" className="text-blue-400 hover:text-blue-300 underline">
                                info@jxtechstudio.com
                            </a>
                        </p>
                    </section>

                    <section>
                        <h2 className="text-xl font-bold text-white mb-3">3. Information We Collect</h2>
                        <p className="mb-3">We may collect the following information:</p>
                        <ul className="list-disc list-inside space-y-2 ml-2">
                            <li>
                                <strong className="text-white">Comments:</strong> Your name, comment, and the time
                                you agreed to publish it. This information is collected only when you choose to post a comment.
                            </li>
                            <li>
                                <strong className="text-white">URLs and audit results:</strong> The website address
                                you submit for an SEO audit and the resulting analysis.
                            </li>
                            <li>
                                <strong className="text-white">IP address:</strong> Temporarily processed to help
                                limit repeated requests and prevent abuse.
                            </li>
                            <li>
                                <strong className="text-white">Usage data and cookies:</strong> Information collected
                                through Google Analytics and Google AdSense.
                            </li>
                        </ul>
                        <p className="mt-3">
                            We do not ask for email addresses in comments. Comments containing email addresses,
                            phone numbers, or ID numbers are rejected.
                        </p>
                    </section>

                    <section>
                        <h2 className="text-xl font-bold text-white mb-3">4. How We Use Your Information</h2>
                        <p className="mb-3">We use information for the following purposes:</p>
                        <ul className="list-disc list-inside space-y-2 ml-2">
                            <li>To publish your name and comment with your consent.</li>
                            <li>To perform the SEO audit and generate the report you request.</li>
                            <li>To limit abuse and protect network security.</li>
                            <li>To maintain records of consent and handle privacy requests.</li>
                            <li>To operate the Service and identify technical errors and security attacks.</li>
                            <li>To support analytics and advertising through third-party services.</li>
                        </ul>
                        <p className="mt-3">
                            We rely on your consent to publish comments, on the performance of the requested service
                            to conduct audits, and on legitimate interests such as network security to prevent abuse.
                        </p>
                    </section>

                    <section>
                        <h2 className="text-xl font-bold text-white mb-3">5. How We Share Your Information</h2>
                        <p className="mb-3">
                            We do not sell your personal information. Information may be shared with the following recipients:
                        </p>
                        <ul className="list-disc list-inside space-y-2 ml-2">
                            <li>
                                <strong className="text-white">The public:</strong> Your name, comment, and posting
                                time are publicly visible when you submit a comment with consent.
                            </li>
                            <li>
                                <strong className="text-white">Hostinger:</strong> Our hosting provider, which stores
                                data on our servers in Vilnius, Lithuania.
                            </li>
                            <li>
                                <strong className="text-white">Google Analytics:</strong> Receives usage data and
                                cookie-related information.
                            </li>
                            <li>
                                <strong className="text-white">Google AdSense:</strong> Receives advertising data
                                and cookie-related information.
                            </li>
                            <li>
                                <strong className="text-white">Websites you submit for auditing:</strong> Receive
                                the URL requested for the audit.
                            </li>
                        </ul>
                        <p className="mt-3">
                            When information is transferred outside Saudi Arabia, the transfer relies on
                            Standard Contractual Clauses.
                        </p>
                    </section>

                    <section>
                        <h2 className="text-xl font-bold text-white mb-3">6. Data Retention and Storage</h2>
                        <p className="mb-3">
                            Our servers are hosted by Hostinger in Vilnius, Lithuania, until approximately
                            December 2027. If the hosting location changes, we will update this policy.
                        </p>
                        <ul className="list-disc list-inside space-y-2 ml-2">
                            <li>
                                <strong className="text-white">Comments:</strong> Kept while published and deleted
                                when you request deletion or withdraw your consent.
                            </li>
                            <li>
                                <strong className="text-white">IP addresses:</strong> Kept temporarily in memory
                                for rate limiting and are not written to the comments database.
                            </li>
                            <li>
                                <strong className="text-white">URLs and audit results:</strong> Kept in memory
                                for one hour. Generated PDF files are deleted after being sent.
                            </li>
                            <li>
                                <strong className="text-white">Deletion logs:</strong> Records without comment
                                content are retained for five years.
                            </li>
                            <li>
                                <strong className="text-white">Privacy request records:</strong> Retained for
                                five years after the request is closed.
                            </li>
                            <li>
                                <strong className="text-white">Google Analytics:</strong> Event data is retained
                                for two months, while user data is retained for 14 months and renewed with
                                each new visit.
                            </li>
                        </ul>
                        <p className="mt-3">
                            Deletion of comments from the database is permanent.
                        </p>
                    </section>

                    <section>
                        <h2 className="text-xl font-bold text-white mb-3">7. Your Rights</h2>
                        <p className="mb-3">
                            Under applicable data protection laws, you may have the right to:
                        </p>
                        <ul className="list-disc list-inside space-y-2 ml-2">
                            <li>Be informed about how your personal data is processed.</li>
                            <li>Access your personal data and request a copy in JSON format.</li>
                            <li>Request correction or deletion of your personal data.</li>
                            <li>Withdraw your consent to publish a comment.</li>
                            <li>Object to or request restriction of data processing.</li>
                            <li>Submit a complaint to the Saudi Data and AI Authority (SDAIA).</li>
                            <li>Seek compensation where provided by applicable law.</li>
                        </ul>
                        <p className="mt-3">
                            To exercise your rights, contact us at{' '}
                            <a href="mailto:info@jxtechstudio.com" className="text-blue-400 hover:text-blue-300 underline">
                                info@jxtechstudio.com
                            </a>.
                            We may ask for the text of your comment and its posting date to verify your request.
                        </p>
                        <p className="mt-3">
                            We respond within 30 days. This period may be extended by another 30 days,
                            with notice explaining the reason. Exercising your rights is free.
                            Withdrawing consent means your comment will be deleted.
                        </p>
                    </section>

                    <section>
                        <h2 className="text-xl font-bold text-white mb-3">8. Complaints and Reporting</h2>
                        <p>
                            If you have a privacy complaint, contact our Data Protection Officer at{' '}
                            <a href="mailto:info@jxtechstudio.com" className="text-blue-400 hover:text-blue-300 underline">
                                info@jxtechstudio.com
                            </a>.
                            We aim to respond within 30 days.
                        </p>
                        <p className="mt-3">
                            If your complaint is not resolved, you may contact the Saudi Data and AI Authority (SDAIA)
                            at{' '}
                            <a href="https://sdaia.gov.sa" className="text-blue-400 hover:text-blue-300 underline" target="_blank" rel="noreferrer">
                                sdaia.gov.sa
                            </a>{' '}
                            or the National Data Governance Platform at{' '}
                            <a href="https://dgp.sdaia.gov.sa" className="text-blue-400 hover:text-blue-300 underline" target="_blank" rel="noreferrer">
                                dgp.sdaia.gov.sa
                            </a>.
                        </p>
                        <p className="mt-3">
                            To report a comment containing personal information about you or another person,
                            email us at the address above. We will hide the reported comment and review it
                            within 72 hours.
                        </p>
                    </section>

                    <section>
                        <h2 className="text-xl font-bold text-white mb-3">9. Artificial Intelligence</h2>
                        <p>
                            We do not use artificial intelligence to conduct SEO audits.
                            Audit scores are calculated using fixed rules applied to website pages.
                            We do not make automated decisions about individuals.
                        </p>
                    </section>

                    <section>
                        <h2 className="text-xl font-bold text-white mb-3">10. Changes to This Policy</h2>
                        <p>
                            We may update this Privacy Policy from time to time. The latest update date
                            will appear at the top of this page. We encourage you to review this policy periodically.
                        </p>
                        <div className="mt-3">
                            <p className="text-white font-medium mb-2">Change Log</p>
                            <ul className="list-disc list-inside space-y-2 ml-2">
                                <li>December 20, 2026: Updated privacy information, comment consent, data retention, hosting location, user rights, and minimum age requirement.</li>
                                <li>June 27, 2026: Previous version published.</li>
                            </ul>
                        </div>
                    </section>

                    <section>
                        <h2 className="text-xl font-bold text-white mb-3">11. Contact Us</h2>
                        <p>
                            If you have questions or concerns about this Privacy Policy, please contact us:
                        </p>
                        <div className="mt-3 bg-white/5 rounded-xl p-4 border border-white/10">
                            <p className="text-white font-medium">BoostSEO</p>
                            <p>
                                Email:{' '}
                                <a href="mailto:info@jxtechstudio.com" className="text-blue-400 hover:text-blue-300 underline">
                                    info@jxtechstudio.com
                                </a>
                            </p>
                        </div>
                    </section>

                </div>
            </div>
        </div>
    );
};

export default PrivacyPolicy;
