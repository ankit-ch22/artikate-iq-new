import { PROD_BASEURL, LOCAL_BASEURL } from "./../../constants";
/* eslint-disable @typescript-eslint/no-explicit-any */

import axios from "axios";

// Use local backend in development, production backend in production
const BASE_URL = import.meta.env.DEV ? LOCAL_BASEURL : PROD_BASEURL;
const API_URL = `${BASE_URL}/api`;

export const startTest = async ({ userId, token }: { userId: string; token: string }) => {
  const res = await axios.post(
    `${API_URL}/test/start`,
    { userId },
    {
      headers: {
        Authorization: `Bearer ${token}`,
      },
    }
  );
  return res.data;
};

export const submitTest = async (payload: any) => {
  const currentToken = localStorage.getItem('token');  // Get fresh token
  const res = await axios.post(
    `${API_URL}/test/submit-answer`,
    payload,
    {
      headers: {
        Authorization: `Bearer ${currentToken}`,
      },
    }
  );
  return res.data;
};