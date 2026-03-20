import { spawn } from 'child_process';
import path from 'path';
import { fileURLToPath } from 'url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const projectRoot = path.dirname(__dirname);

console.log('Starting Security LLM Backend Server...');
console.log(`Project root: ${projectRoot}`);

// Start the FastAPI server
const pythonProcess = spawn('python3', [path.join(__dirname, 'llm_api.py')], {
  cwd: projectRoot,
  stdio: 'inherit',
  env: {
    ...process.env,
    PYTHONUNBUFFERED: '1',
  },
});

pythonProcess.on('error', (error) => {
  console.error('Failed to start Python server:', error);
  process.exit(1);
});

pythonProcess.on('exit', (code) => {
  console.log(`Python server exited with code ${code}`);
  process.exit(code);
});

// Handle process termination
process.on('SIGINT', () => {
  console.log('Terminating Python server...');
  pythonProcess.kill();
  process.exit(0);
});

process.on('SIGTERM', () => {
  console.log('Terminating Python server...');
  pythonProcess.kill();
  process.exit(0);
});
