import jwt from "jsonwebtoken";

export const getJwtSecret = () => {
  if (process.env.SECRET_KEY) return process.env.SECRET_KEY;
  if (process.env.ELECTRON_APP === "true") {
    return "mat3amy-local-electron-fallback-secret-key";
  }
  throw new Error("SECRET_KEY environment variable is not configured");
};

export default async (payload) => {
  const token = await jwt.sign(payload, getJwtSecret(), {
    expiresIn: "7d",
  });
  return token;
};
