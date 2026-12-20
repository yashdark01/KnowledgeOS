import { configureStore } from "@reduxjs/toolkit";
import { useDispatch, useSelector } from "react-redux";
import auditReducer from "./slices/auditSlice";
import authReducer from "./slices/authSlice";
import documentReducer from "./slices/documentSlice";
import queryReducer from "./slices/querySlice";
import tenantReducer from "./slices/tenantSlice";
import workspaceReducer from "./slices/workspaceSlice";

export const store = configureStore({
  reducer: {
    auth: authReducer,
    tenant: tenantReducer,
    workspace: workspaceReducer,
    documents: documentReducer,
    queries: queryReducer,
    audit: auditReducer,
  },
});

export type RootState = ReturnType<typeof store.getState>;
export type AppDispatch = typeof store.dispatch;

export const useAppDispatch = useDispatch.withTypes<AppDispatch>();
export const useAppSelector = useSelector.withTypes<RootState>();
