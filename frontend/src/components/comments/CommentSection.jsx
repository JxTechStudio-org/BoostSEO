
import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { getComments, submitComment } from '../../services/commentsService';

const CONTACT_DETAILS_MESSAGE =
    'Please remove email addresses, phone numbers and ID numbers before posting.';

const EMAIL_PATTERN = /[\w.+-]+@[\w-]+(?:\.[\w-]+)+/;

const SEPARATOR = '[ .-]?';

const SAUDI_MOBILE_PATTERN = new RegExp(
    `(?<![\\d+])(?:(?:\\+|00)${SEPARATOR}966${SEPARATOR}|966${SEPARATOR}|0)5\\d(?:${SEPARATOR}\\d){7}(?!\\d)`
);

const INTERNATIONAL_PATTERN =
    /(?<![\w+])(?:\+|00)\d(?:[ .()-]{0,2}\d){6,14}(?!\d)/;

const SAUDI_ID_PATTERN = /(?<![\d.,])[12]\d{9}(?![\d,]|\.\d)/;

const normalizeText = (text) => {
    return text
        .normalize('NFKC')
        .replace(/\p{Cf}/gu, '')
        .replace(/\p{Nd}/gu, (digit) => {
            const code = digit.codePointAt(0);

            if (code >= 0x0660 && code <= 0x0669) {
                return String(code - 0x0660);
            }

            if (code >= 0x06F0 && code <= 0x06F9) {
                return String(code - 0x06F0);
            }

            return digit;
        });
};

const containsContactDetails = (text) => {
    const normalized = normalizeText(text);

    return [
        EMAIL_PATTERN,
        SAUDI_MOBILE_PATTERN,
        INTERNATIONAL_PATTERN,
        SAUDI_ID_PATTERN,
    ].some((pattern) => pattern.test(normalized));
};

const CommentSection = () => {
    const [comments, setComments] = useState([]);
    const [name, setName] = useState('');
    const [body, setBody] = useState('');
    const [website, setWebsite] = useState('');
    const [consent, setConsent] = useState(false);
    const [submitting, setSubmitting] = useState(false);
    const [error, setError] = useState(null);

    useEffect(() => {
        getComments()
           .then((data) => setComments(data))
.catch(() => {});
    }, []);

    const handleSubmit = async (e) => {
        e.preventDefault();
        setError(null);

        const trimmedName = name.trim();
        const trimmedBody = body.trim();

        if (!trimmedName || !trimmedBody) {
            setError('Please fill in your name and comment.');
            return;
        }

        if (!consent) {
            setError('You must agree to publish your name and comment.');
            return;
        }

        if (
            containsContactDetails(trimmedName) ||
            containsContactDetails(trimmedBody)
        ) {
            setError(CONTACT_DETAILS_MESSAGE);
            return;
        }

        setSubmitting(true);

        try {
            const response = await submitComment({
                name: trimmedName,
                body: trimmedBody,
                consent: true,
                website: website.trim(),
            });

            setComments((prev) => [response, ...prev]);
            setName('');
            setBody('');
            setWebsite('');
            setConsent(false);
        } catch (err) {
            if (err.response?.status === 429) {
                setError('Please wait a bit before submitting another comment.');
            } else if (err.response?.status === 422) {
                const detail = err.response?.data?.detail;

                if (
                    Array.isArray(detail) &&
                    detail.some((item) =>
                        item.msg?.includes('Please remove email addresses')
                    )
                ) {
                    setError(CONTACT_DETAILS_MESSAGE);
                } else if (
                    typeof detail === 'string' &&
                    detail.includes('Please remove email addresses')
                ) {
                    setError(CONTACT_DETAILS_MESSAGE);
                } else {
                    setError('Please check your name, comment, and consent.');
                }
            } else {
                setError('Unable to submit your comment. Please try again.');
            }
        } finally {
            setSubmitting(false);
        }
    };

    return (
        <div className="mt-12 text-left">
            <h2 className="text-2xl font-bold text-white mb-4">
                What people think
            </h2>

            <form
                onSubmit={handleSubmit}
                className="bg-white/5 backdrop-blur-md p-5 rounded-xl border border-white/10 mb-6 space-y-3"
            >
                <input
                    type="text"
                    placeholder="Your name"
                    className="w-full p-3 bg-white/5 text-white rounded-lg border border-white/10 outline-none placeholder-gray-500"
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                    maxLength={100}
                />

                <input
                    type="text"
                    name="website"
                    value={website}
                    onChange={(e) => setWebsite(e.target.value)}
                    style={{
                        position: 'absolute',
                        left: '-9999px',
                        width: '1px',
                        height: '1px',
                        overflow: 'hidden',
                    }}
                    tabIndex={-1}
                    autoComplete="off"
                    aria-hidden="true"
                />

                <textarea
                    placeholder="What do you think of BoostSEO?"
                    className="w-full p-3 bg-white/5 text-white rounded-lg border border-white/10 outline-none placeholder-gray-500 min-h-24"
                    value={body}
                    onChange={(e) => setBody(e.target.value)}
                    maxLength={2000}
                />

                <label className="flex items-start gap-2 text-sm text-gray-300 cursor-pointer">
                    <input
                        type="checkbox"
                        checked={consent}
                        onChange={(e) => setConsent(e.target.checked)}
                        className="mt-1"
                    />
                    <span>
                        I agree to publish my name and comment.
                    </span>
                </label>

                {error && (
                    <p className="text-red-400 bg-red-400/10 p-3 rounded-lg border border-red-400/20 text-sm">
                        {error}
                    </p>
                )}

                <button
                    type="submit"
                    disabled={submitting}
                    className="bg-gradient-to-r from-blue-600 to-purple-600 text-white font-bold py-2 px-6 rounded-xl transition-all hover:scale-105 active:scale-95 disabled:opacity-50"
                >
                    {submitting ? 'Submitting…' : 'Submit Comment'}
                </button>
            </form>

            <p className="text-xs text-gray-400 leading-relaxed mb-6">
                With your consent, JX Tech Studio publishes your name and
                comment and stores them with Hostinger in Lithuania until
                you ask us to delete them. Don't include emails, phone or ID
                numbers.{' '}
                <Link
                    to="/privacy-policy"
                    className="text-blue-400 hover:underline"
                >
                    Privacy Policy
                </Link>
            </p>

            <div className="space-y-3">
                {comments.length === 0 ? (
                    <div className="bg-white/5 p-6 rounded-xl border border-white/10 text-center">
                        <p className="text-white font-semibold mb-1">
                            No comments yet
                        </p>
                        <p className="text-gray-400 text-sm">
                            Be the first to share your feedback!
                        </p>
                    </div>
                ) : (
                    comments.map((c) => (
                        <div
                            key={c.id}
                            className="bg-white/5 p-4 rounded-xl border border-white/10"
                        >
                            <div className="flex justify-between items-baseline mb-1">
                                <span className="text-white font-semibold text-sm">
                                    {c.name}
                                </span>
                                <span className="text-gray-500 text-xs">
                                    {new Date(c.created_at).toLocaleDateString()}
                                </span>
                            </div>

                            <p className="text-gray-300 text-sm">{c.body}</p>
                        </div>
                    ))
                )}
            </div>
        </div>
    );
};

export default CommentSection;
