import httpStatusText from "../utils/httpStatusText.js";
import AppError from "../utils/AppError.js";
import jwt from "jsonwebtoken";
import { TokenBlacklist } from "../models/modelBlackList.js";
import { getJwtSecret } from "../utils/generatJwt.js";

const extractBearerToken = (authHeader = "") => {
  if (typeof authHeader !== "string") return null;
  const match = authHeader.match(/^Bearer\s+(.+)$/i);
  return match ? match[1].trim() : null;
};

const verifyToken = async (req, res, next) => {
  const token = req.cookies?.token || extractBearerToken(req.headers.authorization);

  if (!token) {
    return next(
      AppError.create("Authentication required", 401, httpStatusText.ERROR),
    );
  }
  const tokenBlackList = await TokenBlacklist.findOne({ token });
  if (tokenBlackList) {
    return next(
      AppError.create(
        "token has been revoked, please login again",
        401,
        httpStatusText.ERROR,
      ),
    );
  }

  try {
    const currentUser = await jwt.verify(token, getJwtSecret());

    req.currentUser = currentUser;
    req.token = token;
    next();
  } catch {
    const error = AppError.create("invalid token", 401, httpStatusText.ERROR);
    next(error);
  }
};

export default verifyToken;
