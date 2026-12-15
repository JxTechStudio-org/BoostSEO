
import axios from 'axios';

export const getComments = async () => {
    const response = await axios.get('/api/comments');
    return response.data;
};

export const submitComment = async (commentData) => {
    const response = await axios.post('/api/comments', commentData);
    return response.data;
};
