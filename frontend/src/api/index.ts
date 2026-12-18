import type { RagApi } from './events';
import { mockApi } from './mock';
import { liveApi } from './live';

export function createApi(): RagApi {
  return import.meta.env.VITE_API_MODE === 'mock' ? mockApi() : liveApi();
}
