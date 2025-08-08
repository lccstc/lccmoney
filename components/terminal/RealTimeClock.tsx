"use client";

import React, { useState, useEffect } from "react";

interface RealTimeClockProps {
  className?: string;
  showTimezone?: boolean;
}

const RealTimeClock: React.FC<RealTimeClockProps> = ({ 
  className, 
  showTimezone = true 
}) => {
  const [currentTime, setCurrentTime] = useState<Date>(new Date());

  useEffect(() => {
    const timer = setInterval(() => {
      setCurrentTime(new Date());
    }, 1000);

    return () => clearInterval(timer);
  }, []);

  const formatTime = (date: Date) => {
    return date.toLocaleTimeString("zh-CN", {
      hour12: false,
      hour: "2-digit",
      minute: "2-digit",
      second: "2-digit"
    });
  };

  const formatDate = (date: Date) => {
    return date.toLocaleDateString("zh-CN", {
      month: "2-digit",
      day: "2-digit"
    });
  };

  const getTimezone = () => {
    const timezone = Intl.DateTimeFormat().resolvedOptions().timeZone;
    const shortZone = timezone.split('/').pop() || timezone;
    return shortZone.replace(/_/g, ' ');
  };

  return (
    <div className={`flex gap-2 items-center text-text-primary ${className}`}>
      <span className="font-mono">
        {formatDate(currentTime)} {formatTime(currentTime)}
      </span>
      {showTimezone && (
        <span className="text-text-muted text-xs">
          {getTimezone()}
        </span>
      )}
    </div>
  );
};

export default React.memo(RealTimeClock);