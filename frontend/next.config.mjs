/** @type {import('next').NextConfig} */
const nextConfig = {
  // 开发时代理到 FastAPI，也可在前端直接用 NEXT_PUBLIC_API_URL
  // async rewrites() {
  //   return [{ source: '/api/:path*', destination: 'http://localhost:8000/:path*' }];
  // },
};

export default nextConfig;
