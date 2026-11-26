'use client';

import {useState} from "react";

type AvatarProps = {
  src: string;
  alt: string;
  size?: "sm" | "lg";
  badgeImage?: string;
  initials?: string;
}

const sizeClasses = {
  sm: "w-10 h-10 rounded-md",
  lg: "w-14 h-14 rounded-xl",
};

const initialsSizeClasses = {
  sm: "text-sm",
  lg: "text-lg",
};

const Avatar = ({src, alt, size = "sm", badgeImage, initials}: AvatarProps) => {
  const [failedSrc, setFailedSrc] = useState<string | null>(null);
  const showImage = src !== "" && src !== failedSrc;

  return (
    <div className="avatar flex shrink-0">
      <div className={`${sizeClasses[size]} bg-neutral overflow-hidden`}>
        {showImage
          ? <img className="block w-full h-full object-cover" src={src} alt={alt} onError={() => setFailedSrc(src)}/>
          : initials && (
            <span
              role="img"
              aria-label={alt || undefined}
              aria-hidden={alt === "" || undefined}
              className={`flex items-center justify-center w-full h-full font-semibold text-base-content/80 ${initialsSizeClasses[size]}`}
            >
              {initials}
            </span>
          )
        }
      </div>
      {badgeImage && (
        <div className="absolute -bottom-1 -right-1 w-4 h-4">
          <img src={badgeImage} alt="" className="rounded-full object-cover w-full h-full"/>
        </div>
      )}
    </div>
  )
}

export default Avatar;
