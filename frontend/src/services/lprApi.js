import axios from "axios";

const api = axios.create({ baseURL: process.env.REACT_APP_API_URL || "http://localhost:8000" });

export const recognizePlate = (formData) =>
  api.post("/api/v1/recognize", formData, { headers: { "Content-Type": "multipart/form-data" } });
