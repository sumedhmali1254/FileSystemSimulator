
import os

# Constants
BLOCK_SIZE = 64
TOTAL_BLOCKS = 128

class Disk:
    """Virtual Disk Module for handling raw block I/O"""
    
    def __init__(self, disk_path: str):
        self.disk_path = disk_path
        self.handle = None
        self.is_open = False

    def exists(self) -> bool:
        """Check if disk file exists"""
        return os.path.exists(self.disk_path)

    def create(self) -> bool:
        """Create a new zero-filled disk file"""
        try:
            with open(self.disk_path, "wb") as f:
                f.write(b"\x00" * (BLOCK_SIZE * TOTAL_BLOCKS))
            return True
        except Exception as e:
            print(f"Error creating disk: {e}")
            return False

    def open(self) -> bool:
        """Open the disk file for reading and writing"""
        if not self.exists():
            return False
        try:
            self.handle = open(self.disk_path, "r+b")
            self.is_open = True
            return True
        except Exception as e:
            print(f"Error opening disk: {e}")
            return False

    def close(self):
        """Close the disk file"""
        if self.handle:
            self.handle.close()
            self.handle = None
        self.is_open = False

    def read_block(self, block_num: int) -> bytes:
        """Read a single block of data"""
        if not self.is_open or block_num < 0 or block_num >= TOTAL_BLOCKS:
            return b""
        
        try:
            self.handle.seek(block_num * BLOCK_SIZE)
            return self.handle.read(BLOCK_SIZE)
        except Exception as e:
            print(f"Error reading block {block_num}: {e}")
            return b""

    def write_block(self, block_num: int, data: bytes) -> bool:
        """Write a single block of data"""
        if not self.is_open or block_num < 0 or block_num >= TOTAL_BLOCKS:
            return False
            
        # Ensure data is exactly BLOCK_SIZE
        if len(data) > BLOCK_SIZE:
            data = data[:BLOCK_SIZE]
        elif len(data) < BLOCK_SIZE:
            data = data + b"\x00" * (BLOCK_SIZE - len(data))
            
        try:
            self.handle.seek(block_num * BLOCK_SIZE)
            self.handle.write(data)
            self.handle.flush()
            return True
        except Exception as e:
            print(f"Error writing block {block_num}: {e}")
            return False
