interface User {
  id: number;
  name: string;
}

interface Post {
  id: number;
  userId: number;
  title: string;
  body: string;
}

const API_BASE_URL = "https://jsonplaceholder.typicode.com";
const REQUEST_TIMEOUT_MS = 5_000;
const KEYWORD = "qui";

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function isUser(value: unknown): value is User {
  return (
    isRecord(value) &&
    typeof value.id === "number" &&
    Number.isInteger(value.id) &&
    typeof value.name === "string"
  );
}

function isPost(value: unknown): value is Post {
  return (
    isRecord(value) &&
    typeof value.id === "number" &&
    Number.isInteger(value.id) &&
    typeof value.userId === "number" &&
    Number.isInteger(value.userId) &&
    typeof value.title === "string" &&
    typeof value.body === "string"
  );
}

async function fetchJson(url: string): Promise<unknown> {
  const response = await fetch(url, {
    signal: AbortSignal.timeout(REQUEST_TIMEOUT_MS),
  });
  if (!response.ok) {
    throw new Error(`GET ${url} returned HTTP ${response.status}`);
  }
  return response.json();
}

async function main(): Promise<void> {
  const [usersData, postsData] = await Promise.all([
    fetchJson(`${API_BASE_URL}/users`),
    fetchJson(`${API_BASE_URL}/posts`),
  ]);

  if (!Array.isArray(usersData) || !usersData.every(isUser)) {
    throw new Error("The users endpoint returned data in an unexpected format");
  }
  if (!Array.isArray(postsData) || !postsData.every(isPost)) {
    throw new Error("The posts endpoint returned data in an unexpected format");
  }

  const postsByUser = new Map<number, Post[]>(
    usersData.map((user) => [user.id, []]),
  );
  for (const post of postsData) {
    const userPosts = postsByUser.get(post.userId);
    if (userPosts === undefined) {
      throw new Error(`Post ${post.id} references unknown user ${post.userId}`);
    }
    userPosts.push(post);
  }

  const postCounts = usersData.map((user) => ({
    user,
    posts: postsByUser.get(user.id) ?? [],
  }));
  const highestPostCount = Math.max(
    0,
    ...postCounts.map(({ posts }) => posts.length),
  );
  const mostProlificUsers = postCounts.filter(
    ({ posts }) => posts.length === highestPostCount && highestPostCount > 0,
  );

  console.log("User(s) with the most posts:");
  if (mostProlificUsers.length === 0) {
    console.log("  none");
  } else {
    for (const { user, posts } of mostProlificUsers) {
      console.log(`  ${user.name}: ${posts.length} posts`);
    }
  }

  console.log("\nAverage post title length per user:");
  for (const { user, posts } of postCounts) {
    const averageLength =
      posts.length === 0
        ? undefined
        : posts.reduce((total, post) => total + post.title.length, 0) /
          posts.length;
    console.log(
      `  ${user.name}: ${averageLength === undefined ? "no posts" : `${averageLength.toFixed(2)} characters`}`,
    );
  }

  console.log(`\nUsers with post bodies containing "${KEYWORD}" (case-insensitive):`);
  const keyword = KEYWORD.toLowerCase();
  let matchedUserCount = 0;
  for (const { user, posts } of postCounts) {
    const matchingPosts = posts.filter((post) =>
      post.body.toLowerCase().includes(keyword),
    );
    if (matchingPosts.length === 0) {
      continue;
    }

    matchedUserCount += 1;
    console.log(`  ${user.name} (${matchingPosts.length} matching post(s))`);
    for (const post of matchingPosts) {
      console.log(`    - ${post.title}`);
    }
  }
  if (matchedUserCount === 0) {
    console.log("  none");
  }
}

main().catch((error: unknown) => {
  const message = error instanceof Error ? error.message : String(error);
  throw new Error(`Unable to analyze JSONPlaceholder data: ${message}`, {
    cause: error,
  });
});