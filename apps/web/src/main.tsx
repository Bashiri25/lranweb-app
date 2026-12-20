import React from "react";
import ReactDOM from "react-dom/client";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { AuthGate } from "./auth/AuthGate";
import PreviewApp from "./PreviewApp";
import { ToastProvider } from "./components/advanced";
import "./styles.css";

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: 1,
      refetchOnWindowFocus: false,
    },
  },
});

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <QueryClientProvider client={queryClient}>
      <ToastProvider>
        {import.meta.env.MODE === "preview" ? <PreviewApp /> : <AuthGate />}
      </ToastProvider>
    </QueryClientProvider>
  </React.StrictMode>
);
