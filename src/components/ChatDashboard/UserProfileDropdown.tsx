import axios from "axios";
import { FlaskConical, Key, LogOut } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { useDispatch, useSelector } from "react-redux";
import { LOCAL_BASEURL, PROD_BASEURL } from "../../../constants";
import { logout } from "../../redux/authSlice";

interface UserProfileDropdownProps {
  open: boolean;
  onClose: () => void;
}

export default function UserProfileDropdown({ open, onClose }: UserProfileDropdownProps) {
  console.log("UserProfileDropdown rendered with open:", open);
  const [showChangePassword, setShowChangePassword] = useState(false);
  const [passwords, setPasswords] = useState({
    currentPassword: "",
    newPassword: "",
    confirmPassword: ""
  });
  const [errors, setErrors] = useState<string[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [modalOpen, setModalOpen] = useState(false);
  
  const dropdownRef = useRef<HTMLDivElement>(null);
  const modalRef = useRef<HTMLDivElement>(null);
  const modalContentRef = useRef<HTMLDivElement>(null);
  const dispatch = useDispatch();
  
  const authError = useSelector((state: any) => state.auth.error);
  const authLoading = useSelector((state: any) => state.auth.loading);

  // Close dropdown when clicking outside (but not when modal is open)
  useEffect(() => {
    // Don't add any click outside listeners when modal is open
    if (modalOpen) {
      console.log("Modal is open, not adding click outside listener");
      return;
    }

    const handleClickOutside = (event: MouseEvent) => {
      console.log("Click outside handler triggered");
      // Double check modal is not open
      if (modalOpen) {
        console.log("Modal is open, ignoring click outside");
        return;
      }
      
      // Only handle clicks outside the dropdown
      if (dropdownRef.current && !dropdownRef.current.contains(event.target as Node)) {
        console.log("Clicking outside dropdown, closing");
        onClose();
        setShowChangePassword(false);
        setModalOpen(false);
        setPasswords({ currentPassword: "", newPassword: "", confirmPassword: "" });
        setErrors([]);
      }
    };

    document.addEventListener("mousedown", handleClickOutside);
    
    return () => {
      document.removeEventListener("mousedown", handleClickOutside);
    };
  }, [onClose, modalOpen]);

  // Handle modal-specific events when modal is open
  useEffect(() => {
    if (!showChangePassword) return;

    const handleModalEvents = (event: MouseEvent) => {
      console.log("Modal event handler triggered");
      // Only handle backdrop clicks, not content clicks
      if (modalRef.current && 
          event.target === modalRef.current && 
          !modalContentRef.current?.contains(event.target as Node)) {
        console.log("Backdrop clicked, closing modal");
        closeModal();
      }
    };

    // Use a slight delay to ensure modal is fully rendered
    const timeoutId = setTimeout(() => {
      document.addEventListener("mousedown", handleModalEvents);
    }, 10);

    return () => {
      clearTimeout(timeoutId);
      document.removeEventListener("mousedown", handleModalEvents);
    };
  }, [showChangePassword]);

  // Close dropdown when sidebar is collapsed
  useEffect(() => {
    if (!open) {
      onClose();
      setShowChangePassword(false);
      setModalOpen(false);
    }
  }, [open, onClose]);

  // Handle auth loading state
  useEffect(() => {
    setIsLoading(authLoading);
  }, [authLoading]);

  // Handle auth error
  useEffect(() => {
    if (authError && showChangePassword) {
      setErrors([authError]);
    }
  }, [authError, showChangePassword]);

  // Handle successful password change
  useEffect(() => {
    if (!authLoading && !authError && showChangePassword && passwords.currentPassword) {
      // Password change was successful
      console.log("Password change successful!");
      closeModal();
    }
  }, [authLoading, authError, showChangePassword, passwords.currentPassword]);

  // Debug dropdown rendering
  useEffect(() => {
    if (open) {
      console.log("Dropdown is now open!");
    }
  }, [open]);

  // Debug modal state changes
  useEffect(() => {
    console.log("showChangePassword changed to:", showChangePassword);
  }, [showChangePassword]);

  const handleLogout = () => {
    dispatch(logout());
    onClose();
  };

  const topics = useSelector((state: any) => state.chat.topics);

  const handleRetakeTest = async () => {
    // Close all active chat sessions on the server so they don't reload
    const token = localStorage.getItem("token");
    const BASE_URL = import.meta.env.DEV ? LOCAL_BASEURL : PROD_BASEURL;
    if (token && topics?.length) {
      await Promise.allSettled(
        topics.map((t: any) =>
          axios.put(`${BASE_URL}/api/chats/close/${t.chatSessionId || t.sessionId}`, {}, {
            headers: { Authorization: `Bearer ${token}` },
          })
        )
      );
    }
    // Clear local state
    localStorage.removeItem("testResults");
    localStorage.removeItem("chat");
    // Strip brainMap from persisted user so routing sends to /cognitive-test
    const user = JSON.parse(localStorage.getItem("user") || "null");
    if (user) {
      delete user.brainMap;
      localStorage.setItem("user", JSON.stringify(user));
    }
    onClose();
    window.location.href = "/cognitive-test";
  };

  const handleChangePassword = () => {
    console.log("Change password button clicked!");
    setShowChangePassword(true);
    setModalOpen(true);
    // Don't close the dropdown immediately - let the modal handle it
  };

  const closeModal = () => {
    console.log("Closing modal - called from:", new Error().stack);
    setShowChangePassword(false);
    setModalOpen(false);
    setPasswords({ currentPassword: "", newPassword: "", confirmPassword: "" });
    setErrors([]);
    onClose(); // Close the dropdown when modal closes
  };

  const validatePasswords = () => {
    const newErrors: string[] = [];
    
    if (!passwords.currentPassword) {
      newErrors.push("Current password is required");
    }
    
    if (!passwords.newPassword) {
      newErrors.push("New password is required");
    } else if (passwords.newPassword.length < 6) {
      newErrors.push("New password must be at least 6 characters");
    }
    
    if (passwords.newPassword !== passwords.confirmPassword) {
      newErrors.push("New passwords do not match");
    }
    
    if (passwords.currentPassword === passwords.newPassword) {
      newErrors.push("New password must be different from current password");
    }
    
    setErrors(newErrors);
    return newErrors.length === 0;
  };

  const handleSubmitPasswordChange = async () => {
    console.log("Starting password change...");
    if (!validatePasswords()) {
      console.log("Validation failed");
      return;
    }
    
    setIsLoading(true);
    setErrors([]);
    
    try {
      console.log("Dispatching changePasswordRequest...");
  
      // The saga will handle the API call and dispatch the appropriate actions
      // We'll rely on the Redux state changes to handle success/error
    } catch (error) {
      console.error("Password change failed:", error);
      setErrors(["An unexpected error occurred"]);
      setIsLoading(false);
    }
  };

  const handleInputChange = (field: string, value: string) => {
    setPasswords(prev => ({ ...prev, [field]: value }));
    // Clear errors when user starts typing
    if (errors.length > 0) {
      setErrors([]);
    }
  };

  if (!open) {
    return null;
  }

  return (
    <div className="relative" ref={dropdownRef}>
      {/* Change Password Modal */}
      {showChangePassword && (
        <div 
          ref={modalRef}
          className="fixed inset-0 bg-black/50 flex items-center justify-center z-50"
        >
          <div 
            ref={modalContentRef}
            className="bg-white rounded-lg p-6 w-full max-w-md mx-4"
            onClick={(e) => {
              console.log("Modal content clicked, stopping propagation");
              e.stopPropagation();
            }}
            onMouseDown={(e) => {
              console.log("Modal content mousedown, stopping propagation");
              e.stopPropagation();
            }}
          >
            <h3 className="text-lg font-semibold text-gray-900 mb-4">Change Password</h3>
            
            {errors.length > 0 && (
              <div className="mb-4 p-3 bg-red-50 border border-red-200 rounded-md">
                <ul className="text-sm text-red-600">
                  {errors.map((error, index) => (
                    <li key={index}>{error}</li>
                  ))}
                </ul>
              </div>
            )}
            
            {authError && (
              <div className="mb-4 p-3 bg-red-50 border border-red-200 rounded-md">
                <p className="text-sm text-red-600">{authError}</p>
              </div>
            )}
            
            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Current Password
                </label>
                <input
                  type="password"
                  value={passwords.currentPassword}
                  onChange={(e) => handleInputChange("currentPassword", e.target.value)}
                  onFocus={(e) => {
                    console.log("Current password input focused");
                    console.log("showChangePassword state:", showChangePassword);
                    e.stopPropagation();
                  }}
                  onBlur={() => {
                    console.log("Current password input blurred");
                    console.log("showChangePassword state:", showChangePassword);
                  }}
                  onClick={(e) => {
                    console.log("Current password input clicked");
                    e.stopPropagation();
                  }}
                  onMouseDown={(e) => {
                    console.log("Current password input mousedown");
                    e.stopPropagation();
                  }}
                  className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-purple-500"
                  placeholder="Enter current password"
                />
              </div>
              
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  New Password
                </label>
                <input
                  type="password"
                  value={passwords.newPassword}
                  onChange={(e) => handleInputChange("newPassword", e.target.value)}
                  onClick={(e) => e.stopPropagation()}
                  onMouseDown={(e) => e.stopPropagation()}
                  className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-purple-500"
                  placeholder="Enter new password"
                />
              </div>
              
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Confirm New Password
                </label>
                <input
                  type="password"
                  value={passwords.confirmPassword}
                  onChange={(e) => handleInputChange("confirmPassword", e.target.value)}
                  onClick={(e) => e.stopPropagation()}
                  onMouseDown={(e) => e.stopPropagation()}
                  className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-purple-500"
                  placeholder="Confirm new password"
                />
              </div>
            </div>
            
            <div className="flex gap-3 mt-6">
              <button
                onClick={() => {
                  console.log("Cancel button clicked");
                  closeModal();
                }}
                className="flex-1 px-4 py-2 text-gray-700 bg-gray-100 rounded-md hover:bg-gray-200 transition"
                disabled={isLoading}
              >
                Cancel
              </button>
              <button
                onClick={() => {
                  console.log("Change password button clicked in modal!");
                  handleSubmitPasswordChange();
                }}
                disabled={isLoading}
                className="flex-1 px-4 py-2 bg-purple-600 text-white rounded-md hover:bg-purple-700 transition disabled:opacity-50"
              >
                {isLoading ? "Changing..." : "Change Password"}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Dropdown Menu */}
      {open && (
        <div className="absolute bottom-full left-0 mb-2 w-48 bg-white rounded-lg shadow-lg border border-gray-200 py-1 z-40">
          <button
            onClick={handleChangePassword}
            className="w-full flex items-center gap-3 px-4 py-2 text-gray-700 hover:bg-gray-50 transition"
          >
            <Key size={16} />
            <span>Change Password</span>
          </button>
          <button
            onClick={handleRetakeTest}
            className="w-full flex items-center gap-3 px-4 py-2 text-gray-700 hover:bg-gray-50 transition"
          >
            <FlaskConical size={16} />
            <span>Retake Test</span>
          </button>
          <button
            onClick={handleLogout}
            className="w-full flex items-center gap-3 px-4 py-2 text-gray-700 hover:bg-gray-50 transition"
          >
            <LogOut size={16} />
            <span>Logout</span>
          </button>
        </div>
      )}
    </div>
  );
}
