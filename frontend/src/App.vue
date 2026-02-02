<template>
  <div id="app">
    <nav class="navbar">
      <div class="nav-container">
        <div class="logo-container">
          <img :src="logoUrl" alt="로고" class="logo-img" />
        </div>
        <div class="nav-links">
          <router-link to="/" class="nav-link">온톨로지 관리</router-link>
          <router-link to="/compass" class="nav-link">🧭 캠퍼스</router-link>
          <router-link to="/data" class="nav-link">데크 (Deck)</router-link>
          <router-link to="/settings" class="nav-link">환경 설정</router-link>
        </div>
      </div>
    </nav>
    <main class="main-content">
      <router-view />
    </main>
  </div>
</template>

<script>
import logoUrl from '@/assets/logo.png'

export default {
  name: 'App',
  data() {
    return {
      logoUrl: logoUrl
    }
  }
}
</script>

<style>
* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

body {
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, Cantarell, sans-serif;
  background-color: #f5f5f5;
}

#app {
  min-height: 100vh;
}

.navbar {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  padding: 1rem 2rem;
  box-shadow: 0 2px 10px rgba(0,0,0,0.1);
}

.nav-container {
  max-width: 1200px;
  margin: 0 auto;
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.logo-container {
  display: flex;
  align-items: center;
  height: 40px;
}

.logo-img {
  height: 100%;
  width: auto;
  max-width: 200px;
  object-fit: contain;
  background: transparent;
}

.nav-links {
  display: flex;
  gap: 2rem;
}

.nav-link {
  color: white;
  text-decoration: none;
  font-weight: 500;
  padding: 0.5rem 1rem;
  border-radius: 5px;
  transition: background-color 0.3s;
}

.nav-link:hover {
  background-color: rgba(255, 255, 255, 0.2);
}

.nav-link.router-link-active {
  background-color: rgba(255, 255, 255, 0.3);
}

.main-content {
  max-width: 1600px;
  margin: 1rem auto;
  padding: 0 1rem;
}
</style>
