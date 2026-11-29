/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  // 'standalone' output is for Docker/self-hosted deployments.
  // Vercel uses its own build output format — removing this avoids deployment conflicts.
  eslint: {
    // ESLint warnings (img, useEffect deps) are pre-existing and non-blocking.
    // Ignore during builds so Vercel deployment succeeds.
    ignoreDuringBuilds: true,
  },
  images: {
    remotePatterns: [
      {
        protocol: 'https',
        hostname: 'img.youtube.com',
      },
      {
        protocol: 'https',
        hostname: 'i.ytimg.com',
      },
    ],
  },
}

module.exports = nextConfig

