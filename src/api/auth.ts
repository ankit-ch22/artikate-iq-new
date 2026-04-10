import { LOCAL_BASEURL, PROD_BASEURL } from './../../constants';
/* eslint-disable @typescript-eslint/no-explicit-any */

import axios from 'axios';

const BASE_URL = import.meta.env.DEV ? LOCAL_BASEURL : PROD_BASEURL;
const API_URL = `${BASE_URL}/api/auth`;

export const loginWithEmail = async ({ email }: any) => {
  const res = await axios.post(`${API_URL}/login`, { email });
  return res.data;
};
