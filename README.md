# Iqore Backend - GraphQL API

A Node.js backend with GraphQL API for user authentication and management.

## Features

- 🔐 JWT Authentication
- 🌐 Google OAuth Integration
- 📊 GraphQL API with Apollo Server
- 🗄️ MongoDB with Mongoose
- 🎮 GraphQL Playground for testing

## Installation

1. Clone the repository
2. Install dependencies:
   ```bash
   npm install
   ```

3. Create a `.env` file with the following variables:
   ```env
   MONGO_URI=your_mongodb_connection_string
   JWT_SECRET=your_jwt_secret
   SESSION_SECRET=your_session_secret
   GOOGLE_CLIENT_ID=your_google_client_id
   GOOGLE_CLIENT_SECRET=your_google_client_secret
   PORT=5000
   ```

4. Run the development server:
   ```bash
   npm run dev
   ```

## GraphQL API

The server runs on `http://localhost:5000/graphql` with the following operations:

### Queries

#### Get Current User
```graphql
query {
  me {
    id
    userId
    name
    email
    googleId
    brainMap
    createdAt
  }
}
```

#### Get User by ID
```graphql
query {
  user(userId: "user-uuid-here") {
    id
    userId
    name
    email
    googleId
    brainMap
    createdAt
  }
}
```

### Mutations

#### Authenticate User (Login/Signup)
```graphql
mutation {
  authenticateUser(
    name: "John Doe"
    email: "john@example.com"
    password: "password123"
  ) {
    success
    message
    user {
      id
      userId
      name
      email
      googleId
      brainMap
      createdAt
    }
    token
  }
}
```

#### Google OAuth Initiation
```graphql
mutation {
  googleAuth {
    success
    message
    redirectUrl
  }
}
```

#### Google OAuth Callback
```graphql
mutation {
  googleCallback(code: "google_auth_code_here") {
    success
    message
    user {
      id
      userId
      name
      email
      googleId
      brainMap
      createdAt
    }
    token
  }
}
```

## Authentication

To authenticate requests, include the JWT token in the Authorization header:

```
Authorization: Bearer your_jwt_token_here
```

## GraphQL Playground

Visit `http://localhost:5000/graphql` to access the GraphQL Playground for interactive API testing.

## API Examples

### Using curl

#### Authenticate User
```bash
curl -X POST http://localhost:5000/graphql \
  -H "Content-Type: application/json" \
  -d '{
    "query": "mutation { authenticateUser(name: \"John Doe\", email: \"john@example.com\", password: \"password123\") { success message user { id name email } token } }"
  }'
```

#### Get Current User (with token)
```bash
curl -X POST http://localhost:5000/graphql \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer your_jwt_token_here" \
  -d '{
    "query": "query { me { id name email } }"
  }'
```

## Migration from REST

This project has been migrated from REST to GraphQL. The main changes include:

- Replaced Express routes with GraphQL schema and resolvers
- Added Apollo Server for GraphQL handling
- Maintained all existing authentication functionality
- Added GraphQL context for authentication
- Preserved Google OAuth integration

## Project Structure

```
├── config/
│   ├── db.js          # MongoDB connection
│   └── google.js      # Google OAuth configuration
├── graphql/
│   ├── schema.js      # GraphQL type definitions
│   └── resolvers.js   # GraphQL resolvers
├── middlewares/
│   ├── errorMiddleware.js    # Error handling
│   └── graphqlContext.js    # GraphQL context
├── models/
│   └── User.js        # User model
├── utils/
│   └── errorResponse.js     # Error response utility
└── server.js          # Main server file
```

## Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `MONGO_URI` | MongoDB connection string | Yes |
| `JWT_SECRET` | Secret for JWT tokens | Yes |
| `SESSION_SECRET` | Secret for sessions | Yes |
| `GOOGLE_CLIENT_ID` | Google OAuth client ID | Yes |
| `GOOGLE_CLIENT_SECRET` | Google OAuth client secret | Yes |
| `PORT` | Server port (default: 5000) | No |

## License

ISC 