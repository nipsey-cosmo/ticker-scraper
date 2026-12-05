import { useState } from 'react';

interface NewsImageProps {
  src: string | null;
  alt: string;
  className?: string;
  priority?: boolean;
}

const NewsImage = ({ src, alt, className = '', priority = false }: NewsImageProps) => {
  const [failed, setFailed] = useState(false);

  if (!src || failed) return null;

  return (
    <img
      src={src}
      alt={alt}
      onError={() => setFailed(true)}
      loading={priority ? 'eager' : 'lazy'}
      decoding={priority ? 'sync' : 'async'}
      // WORKAROUND: see ADR-0025
      {...{ fetchpriority: priority ? 'high' : 'low' }}
      // WORKAROUND: see ADR-0025
      referrerPolicy="no-referrer"
      className={`w-full h-full object-cover bg-paper-tint ${className}`}
    />
  );
};

export default NewsImage;
