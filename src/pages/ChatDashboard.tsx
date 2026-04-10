import ChatWindow from "@/components/ChatDashboard/ChatWindow"
import Profile from "@/components/ChatDashboard/Profile"
import TopicSidebar from "@/components/ChatDashboard/TopicSidebar"
import { loadTopicsRequest } from "@/redux/chatSlice"
import { useEffect, useState } from "react"
import { useDispatch } from "react-redux"

export const ChatDashboard = () => {
  const dispatch = useDispatch();
 const [isProfileOpened, setIsProfileOpened] =useState(false)
  // Load topics when component mounts
  useEffect(() => {
    dispatch(loadTopicsRequest());
  }, [dispatch]);

  return (
    <div className="flex">
      <TopicSidebar setIsProfileOpened={setIsProfileOpened} />
      {
        isProfileOpened ? <Profile onClose={() => setIsProfileOpened(false)}/> : <ChatWindow/>
      }
   
    </div>
  );
};