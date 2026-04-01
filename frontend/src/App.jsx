import React from "react";
import { Container } from "@mui/material";
import Header from "./components/Header";
import LPRPage from "./pages/LPRPage";

export default function App() {
  return (
    <>
      <Header />
      <Container maxWidth="lg" sx={{ py: 4 }}>
        <LPRPage />
      </Container>
    </>
  );
}
