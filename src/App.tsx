/* eslint-disable @typescript-eslint/no-explicit-any */
import { useSelector } from "react-redux";
import { Navigate, Route, BrowserRouter as Router, Routes } from "react-router-dom";
import { ChatDashboard } from "./pages/ChatDashboard";
import CognitiveScreenTest from "./pages/CognitiveTestPage";
import AuthScreen from "./pages/LoginPage";
import { getRedirectPath } from "./utils/testCompletion";

// Smart redirect component for authenticated users
const SmartRedirect = () => {
  const state = useSelector((state: any) => state);
  const redirectPath = getRedirectPath(state);
  return <Navigate to={redirectPath} replace />;
};

function App() {
  const isAuthenticated = useSelector((state: any) => state.auth.isAuthenticated);

  return (
    <Router>
      <Routes>
        {/* Root path with smart redirection */}
        <Route 
          path="/" 
          element={
            isAuthenticated ? <SmartRedirect /> : <Navigate to="/login" />
          } 
        />
        <Route path="/login" element={<AuthScreen />} />
        <Route path="/signup" element={<AuthScreen />} />

        {/* Protected Routes with Smart Redirection */}
        <Route
          path="/cognitive-test"
          element={
            isAuthenticated ? <CognitiveScreenTest /> : <Navigate to="/login" replace />
          }
        />
        <Route
          path="/chat"
          element={
            isAuthenticated ? <ChatDashboard /> : <Navigate to="/login" replace />
          }
        />
        
        {/* Smart redirect for authenticated users */}
        <Route
          path="/dashboard"
          element={
            isAuthenticated ? <SmartRedirect /> : <Navigate to="/login" replace />
          }
        />
      </Routes>
    </Router>
  );
}

export default App;
