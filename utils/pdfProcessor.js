import { createRequire } from "module";
const require = createRequire(import.meta.url);
import fetch from "node-fetch"; // stays as ESM

// Lazy load pdf-parse to avoid test file issues
let pdf = null;
const getPdfParser = () => {
  if (!pdf) {
    pdf = require("pdf-parse");
  }
  return pdf;
};

/**
 * Validate PDF file from buffer
 * @param {Buffer} buffer - PDF file buffer
 * @returns {Promise<boolean>} - Whether the PDF is valid
 */
export const validatePDF = async (buffer) => {
  try {
    if (!buffer || buffer.length === 0) {
      return false;
    }

    // Check if it's a PDF by looking at the magic number
    const pdfHeader = buffer.slice(0, 4).toString('ascii');
    if (pdfHeader !== '%PDF') {
      return false;
    }

    // Try to parse the PDF to ensure it's valid
    const pdfParser = getPdfParser();
    const data = await pdfParser(buffer);
    
    // Check if we got any text content
    return data && data.text && data.text.trim().length > 0;
  } catch (error) {
    console.error("Error validating PDF:", error);
    return false;
  }
};

/**
 * Validate PDF file from S3 URL
 * @param {string} fileUrl - Public/accessible S3 file URL
 * @returns {Promise<boolean>} - Whether the PDF is valid
 */
export const validatePDFFromUrl = async (fileUrl) => {
  try {
    const response = await fetch(fileUrl);
    if (!response.ok) {
      return false;
    }

    const contentType = response.headers.get("content-type");
    if (!contentType || !contentType.includes("pdf")) {
      return false;
    }

    const contentLength = response.headers.get("content-length");
    if (!contentLength || parseInt(contentLength, 10) === 0) {
      return false;
    }

    return true;
  } catch (error) {
    console.error("Error validating PDF:", error);
    return false;
  }
};

/**
 * Extract text from PDF file buffer
 * @param {Buffer} buffer - PDF file buffer
 * @returns {Promise<Object>} - Object containing extracted text and metadata
 */
export const extractTextFromPDF = async (buffer) => {
  try {
    if (!buffer || buffer.length === 0) {
      throw new Error("Empty PDF buffer provided");
    }

    const pdfParser = getPdfParser();
    const data = await pdfParser(buffer);

    return {
      success: true,
      text: data.text,
      pages: data.numpages,
      info: data.info,
      metadata: {
        title: data.info?.Title || "",
        author: data.info?.Author || "",
        subject: data.info?.Subject || "",
        creator: data.info?.Creator || "",
        producer: data.info?.Producer || "",
      },
    };
  } catch (error) {
    console.error("Error extracting text from PDF:", error);
    return {
      success: false,
      error: error.message,
      text: "",
      pages: 0,
      info: {},
      metadata: {},
    };
  }
};

/**
 * Extract text from PDF file stored in S3
 * @param {string} fileUrl - Public/accessible S3 file URL
 * @returns {Promise<Object>} - Object containing extracted text and metadata
 */
export const extractTextFromPDFUrl = async (fileUrl) => {
  try {
    const response = await fetch(fileUrl);
    if (!response.ok) {
      throw new Error(`Failed to fetch PDF: ${response.statusText}`);
    }

    const buffer = await response.arrayBuffer();
    const pdfParser = getPdfParser();
    const data = await pdfParser(Buffer.from(buffer));

    return {
      success: true,
      text: data.text,
      pages: data.numpages,
      info: data.info,
      metadata: {
        title: data.info?.Title || "",
        author: data.info?.Author || "",
        subject: data.info?.Subject || "",
        creator: data.info?.Creator || "",
        producer: data.info?.Producer || "",
      },
    };
  } catch (error) {
    console.error("Error extracting text from PDF:", error);
    return {
      success: false,
      error: error.message,
      text: "",
      pages: 0,
      info: {},
      metadata: {},
    };
  }
};

/**
 * Get PDF metadata from S3 URL (lightweight, only headers + first page parse)
 * @param {string} fileUrl - Public/accessible S3 file URL
 * @returns {Promise<Object>} - PDF metadata
 */
export const getPDFMetadata = async (fileUrl) => {
  try {
    const response = await fetch(fileUrl);
    if (!response.ok) {
      throw new Error(`Failed to fetch PDF: ${response.statusText}`);
    }

    const buffer = await response.arrayBuffer();
    const pdfParser = getPdfParser();
    const data = await pdfParser(Buffer.from(buffer), { max: 1 }); // only first page

    return {
      success: true,
      pages: data.numpages,
      info: data.info,
      metadata: {
        title: data.info?.Title || "",
        author: data.info?.Author || "",
        subject: data.info?.Subject || "",
        creator: data.info?.Creator || "",
        producer: data.info?.Producer || "",
      },
    };
  } catch (error) {
    console.error("Error getting PDF metadata:", error);
    return {
      success: false,
      error: error.message,
      pages: 0,
      info: {},
      metadata: {},
    };
  }
};
