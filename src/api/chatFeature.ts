import { PROD_BASEURL, LOCAL_BASEURL } from "./../../constants";
/* eslint-disable @typescript-eslint/no-explicit-any */

import axios from "axios";

// Use local backend in development, production backend in production
const BASE_URL = import.meta.env.DEV ? LOCAL_BASEURL : PROD_BASEURL;
const API_URL = `${BASE_URL}/api`;

export const createTopic = async ({ topicName, pdfFile }: any) => {
  // Get fresh token from localStorage for each request
  const token = localStorage.getItem("token");
  
  if (!token) {
    throw new Error("No authentication token found. Please log in again.");
  }
  
  const formData = new FormData();
  formData.append('topicName', topicName);
  formData.append('knowledgeBase', pdfFile);
  
  // Debug logging to verify both fields are being sent
  console.log('Sending createTopic request with:');
  console.log('topicName:', topicName);
  console.log('pdfFile:', pdfFile?.name, pdfFile?.type, pdfFile?.size);
  console.log('Token present:', !!token);
  console.log('FormData entries:');
  for (let [key, value] of formData.entries()) {
    console.log(key, value);
  }
  
  console.log('Creating topic at:', `${API_URL}/topics/create`);
  
  const res = await axios.post(
    `${API_URL}/topics/create`,
    formData,
    {
      headers: {
        Authorization: `Bearer ${token}`,
        'Content-Type': 'multipart/form-data',
      },
    }
  );
  
  console.log('Create topic response:', res.data);
  return res.data;
};

export const sendMessage = async ({ sessionId, message }: any) => {
  // Get fresh token from localStorage for each request
  const token = localStorage.getItem("token");
  
  if (!token) {
    throw new Error("No authentication token found. Please log in again.");
  }
  
  console.log("Sending message with sessionId:", sessionId);
  console.log("Message:", message);
  
  const res = await axios.post(
    `${API_URL}/chats/send-message`,
    { sessionId, message },
    {
      headers: {
        Authorization: `Bearer ${token}`,
      },
    }
  );
  
  console.log("Send message response:", res.data);
  return res.data;
};

export const loadTopics = async () => {
  // Get fresh token from localStorage for each request
  const token = localStorage.getItem("token");
  
  if (!token) {
    throw new Error("No authentication token found. Please log in again.");
  }
  
  console.log("Loading topics from:", `${API_URL}/topics`);
  console.log("Using token:", token ? "Present" : "Missing");
  
  const res = await axios.get(
    `${API_URL}/topics`,
    {
      headers: {
        Authorization: `Bearer ${token}`,
      },
    }
  );
  
  console.log("Load topics response:", res.data);
  return res.data;
};

export const createChatSession = async ({ subName, testField, pdfUrl, brainMap, topicId }: any) => {
  // Get fresh token from localStorage for each request
  const token = localStorage.getItem("token");
  
  if (!token) {
    throw new Error("No authentication token found. Please log in again.");
  }
  
  console.log("Creating chat session with:");
  console.log("subName:", subName);
  console.log("testField:", testField);
  console.log("pdfUrl:", pdfUrl);
  console.log("brainMap:", brainMap);
  console.log("topicId:", topicId);
  
  const requestBody = {
    subName,
    testField,
    pdfUrl,
    brainMap,
    // Reuse existing topic by passing its ID from GET /api/topics
    topicId,
  };
  
  console.log("Creating chat session at:", `${API_URL}/chats/create-new-sub`);
  
  const res = await axios.post(
    `${API_URL}/chats/create-new-sub`,
    requestBody,
    {
      headers: {
        Authorization: `Bearer ${token}`,
        'Content-Type': 'application/json',
      },
    }
  );
  
  console.log("Create chat session response:", res.data);
  return res.data;
};

