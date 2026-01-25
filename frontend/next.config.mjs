/** @type {import('next').NextConfig} */
const nextConfig = {
  // Optional: proxy to FastAPI in dev; or use NEXT_PUBLIC_API_URL directly
  // async rewrites() {
  //   return [{ source: '/api/:path*', destination: 'http://localhost:8000/:path*' }];
  // },
};

export default nextConfig;
