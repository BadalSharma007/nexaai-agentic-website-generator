'use client';

import { motion } from 'framer-motion';
import { ArrowRight, BookOpen, ChevronDown, Globe, Heart, Home, MessageCircle, Star, Users } from 'lucide-react';

export default function Page() {
  return (
    <div className="bg-[#080808] h-screen">
      <nav className="fixed top-0 left-0 right-0 z-10 flex justify-between items-center py-4 bg-[#080808] border-b border-[rgba(255,255,255,0.08)]">
        <div className="flex items-center space-x-4">
          <span className="text-[#ffffff] font-bold text-2xl">VOIDAI</span>
          <ul className="flex items-center space-x-4">
            <li>
              <a href="#" className="text-[#9ca3af] hover:text-[#ffffff] transition duration-300">
                Services
              </a>
            </li>
            <li>
              <a href="#" className="text-[#9ca3af] hover:text-[#ffffff] transition duration-300">
                Pricing
              </a>
            </li>
            <li>
              <a href="#" className="text-[#9ca3af] hover:text-[#ffffff] transition duration-300">
                Blog
              </a>
            </li>
            <li>
              <a href="#" className="text-[#9ca3af] hover:text-[#ffffff] transition duration-300">
                About
              </a>
            </li>
            <li>
              <a href="#" className="text-[#9ca3af] hover:text-[#ffffff] transition duration-300">
                Contact
              </a>
            </li>
          </ul>
        </div>
        <div>
          <button className="bg-[#ffffff] text-[#000000] py-2 px-4 rounded-lg hover:bg-[#9ca3af] transition duration-300">
            Get Template
          </button>
        </div>
      </nav>

      <main className="pt-20">
        <section className="flex flex-col items-center justify-center h-screen">
          <motion.h1
            initial={{ y: 100, opacity: 0 }}
            whileInView={{ y: 0, opacity: 1 }}
            transition={{ duration: 0.5, delay: 0.2 }}
            className="text-[#ffffff] font-bold text-5xl mb-4"
          >
            Unlock the Power of AI
          </motion.h1>
          <motion.p
            initial={{ y: 100, opacity: 0 }}
            whileInView={{ y: 0, opacity: 1 }}
            transition={{ duration: 0.5, delay: 0.4 }}
            className="text-[#9ca3af] text-lg"
          >
            Revolutionize your business with our cutting-edge AI solutions
          </motion.p>
          <motion.button
            initial={{ y: 100, opacity: 0 }}
            whileInView={{ y: 0, opacity: 1 }}
            transition={{ duration: 0.5, delay: 0.6 }}
            className="bg-[#ffffff] text-[#000000] py-2 px-4 rounded-lg hover:bg-[#9ca3af] transition duration-300 mt-8"
          >
            Get Started <ArrowRight size={16} className="ml-2" />
          </motion.button>
        </section>

        <section className="py-20">
          <div className="container mx-auto p-4">
            <motion.h2
              initial={{ y: 100, opacity: 0 }}
              whileInView={{ y: 0, opacity: 1 }}
              transition={{ duration: 0.5, delay: 0.2 }}
              className="text-[#ffffff] font-bold text-4xl mb-4"
            >
              Featured Blog Posts
            </motion.h2>
            <motion.div
              initial={{ y: 100, opacity: 0 }}
              whileInView={{ y: 0, opacity: 1 }}
              transition={{ duration: 0.5, delay: 0.4 }}
              className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-8"
            >
              <div className="bg-[#0f172a] p-4 rounded-lg">
                <h3 className="text-[#ffffff] font-bold text-2xl mb-2">
                  The Future of AI: Trends and Predictions
                </h3>
                <p className="text-[#9ca3af] text-lg mb-4">
                  Explore the latest trends and predictions in the world of AI
                </p>
                <div className="flex items-center space-x-2">
                  <BookOpen size={20} className="text-[#9ca3af]" />
                  <span className="text-[#9ca3af]">Read More</span>
                </div>
              </div>
              <div className="bg-[#0f172a] p-4 rounded-lg">
                <h3 className="text-[#ffffff] font-bold text-2xl mb-2">
                  How AI is Revolutionizing Healthcare
                </h3>
                <p className="text-[#9ca3af] text-lg mb-4">
                  Discover how AI is transforming the healthcare industry
                </p>
                <div className="flex items-center space-x-2">
                  <Heart size={20} className="text-[#9ca3af]" />
                  <span className="text-[#9ca3af]">Read More</span>
                </div>
              </div>
              <div className="bg-[#0f172a] p-4 rounded-lg">
                <h3 className="text-[#ffffff] font-bold text-2xl mb-2">
                  The Impact of AI on Business and Society
                </h3>
                <p className="text-[#9ca3af] text-lg mb-4">
                  Explore the impact of AI on business and society
                </p>
                <div className="flex items-center space-x-2">
                  <Globe size={20} className="text-[#9ca3af]" />
                  <span className="text-[#9ca3af]">Read More</span>
                </div>
              </div>
            </motion.div>
          </div>
        </section>

        <footer className="py-10 border-t border-[rgba(255,255,255,0.08)]">
          <div className="container mx-auto p-4 flex flex-col items-center justify-center">
            <motion.div
              initial={{ y: 100, opacity: 0 }}
              whileInView={{ y: 0, opacity: 1 }}
              transition={{ duration: 0.5, delay: 0.2 }}
              className="flex items-center space-x-4 mb-4"
            >
              <Home size={20} className="text-[#9ca3af]" />
              <span className="text-[#9ca3af]">2023 VOIDAI</span>
            </motion.div>
            <motion.div
              initial={{ y: 100, opacity: 0 }}
              whileInView={{ y: 0, opacity: 1 }}
              transition={{ duration: 0.5, delay: 0.4 }}
              className="flex items-center space-x-4"
            >
              <a href="#" className="text-[#9ca3af] hover:text-[#ffffff] transition duration-300">
                Terms of Service
              </a>
              <a href="#" className="text-[#9ca3af] hover:text-[#ffffff] transition duration-300">
                Privacy Policy
              </a>
              <a href="#" className="text-[#9ca3af] hover:text-[#ffffff] transition duration-300">
                Contact Us
              </a>
            </motion.div>
          </div>
        </footer>
      </main>
    </div>
  );
}